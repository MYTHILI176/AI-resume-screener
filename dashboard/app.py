"""
dashboard/app.py
-----------------
Streamlit dashboard for resume screening.
Run: streamlit run dashboard/app.py
"""

from __future__ import annotations
import sys
import json
import tempfile
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.ranker import rank_resumes, save_results

st.set_page_config(page_title="AI Resume Screener", page_icon="🧠", layout="wide")

# Initialize session state
if "df" not in st.session_state:
    st.session_state.df = None

st.title("🧠 AI Resume Screener")
st.caption("Parse Resumes → Extract Skills → Calculate Similarity → Rank Candidates → Generate Explanations")

# ===== SIDEBAR: FILE UPLOADS =====
with st.sidebar:
    st.header("📁 Screen Resumes")
    st.subheader("1️⃣ Upload Job Description")
    
    jd_file = st.file_uploader("Job Description (JSON)", type=["json"], key="jd_upload")
    jd_path = None
    if jd_file:
        jd_content = json.load(jd_file)
        jd_temp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(jd_content, jd_temp)
        jd_temp.close()
        jd_path = jd_temp.name
        st.success("✅ JD loaded")
    
    st.subheader("2️⃣ Upload Resumes")
    st.caption("Supports: PDF, DOCX, TXT")
    resume_files = st.file_uploader(
        "Resume files", 
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        key="resume_upload"
    )
    
    resumes_dir = None
    if resume_files:
        st.info(f"📄 {len(resume_files)} resume(s) ready")
        resumes_dir = tempfile.mkdtemp()
        for uploaded_file in resume_files:
            file_path = Path(resumes_dir) / uploaded_file.name
            file_path.write_bytes(uploaded_file.read())
    
    st.divider()
    st.subheader("3️⃣ Screening Settings")
    max_candidates = max(2, min(10, len(resume_files) if resume_files else 5))
    shortlist_size = st.slider("Top-N shortlist", 1, max_candidates, min(5, max_candidates))
    score_threshold = st.slider("Minimum score to shortlist", 0, 100, 50)
    use_llm = st.checkbox("Generate AI explanations", value=False)
    
    st.divider()
    st.subheader("4️⃣ Run Screening")
    
    if st.button("🚀 Screen Candidates", type="primary", use_container_width=True):
        if not jd_path or not resumes_dir:
            st.error("❌ Please upload both Job Description and Resumes")
        else:
            with st.spinner("🔍 Parsing resumes, extracting skills, calculating scores..."):
                try:
                    st.session_state.df = rank_resumes(
                        resumes_dir=resumes_dir,
                        job_description_path=jd_path,
                        shortlist_size=shortlist_size,
                        score_threshold=score_threshold,
                        generate_explanations=use_llm,
                    )
                    save_results(st.session_state.df, "output")
                    st.success(f"✅ Screened {len(st.session_state.df)} candidates!")
                    st.balloons()
                except Exception as e:
                    st.error(f"❌ Error: {str(e)[:300]}")
    
    st.divider()
    if st.button("📥 Load Sample Results", use_container_width=True):
        default_path = Path("output/ranked_candidates.json")
        if default_path.exists():
            st.session_state.df = pd.read_json(default_path)
            st.success("✅ Sample results loaded!")
        else:
            st.warning("No sample results found")

# Main content
df = st.session_state.df

if df is None or df.empty:
    st.info("👈 **Step 1:** Upload Job Description (JSON)\n\n👈 **Step 2:** Upload Resume Files (PDF/DOCX/TXT)\n\n👈 **Step 3:** Click 'Screen Candidates'")
    st.stop()

df = df.sort_values("rank", ascending=True)

# Dynamically re-apply shortlist logic so loaded sample data respects current sliders
df["shortlisted"] = (df["rank"] <= shortlist_size) & (df["final_score"] >= score_threshold)

# ===== SUMMARY METRICS =====
st.divider()
st.markdown("### Resume Screening Results")
st.markdown(f"{len(df)} candidates screened against the selected Job Description")

col1, col2, col3 = st.columns(3)
col1.metric("Total Candidates", len(df))
col2.metric("Shortlisted", int(df["shortlisted"].sum()))
col3.metric("Avg. Score", f"{df['final_score'].mean():.1f}")

st.divider()
st.info(f"💡 **Shortlist Logic:** Candidates are shortlisted if they rank in the Top {shortlist_size} **AND** score at least {score_threshold}/100.")

# ===== RANKED TABLE =====
st.subheader("📋 Ranked Candidates")

display_df = df.copy()
display_df["Overall"] = display_df["final_score"].apply(lambda s: f"{s:.1f}/100")

def format_skills(row):
    req_cov = row.get("required_skill_coverage", 0)
    pref_cov = row.get("preferred_skill_coverage", 0)
    return f"Req: {req_cov:.0%}, Pref: {pref_cov:.0%}"
display_df["Skills"] = display_df.apply(format_skills, axis=1)

def format_nlp(row):
    tfidf = row.get("tfidf_similarity", 0)
    sem = row.get("semantic_similarity", 0)
    if sem is not None:
        return f"Lex: {tfidf:.0%}, Sem: {sem:.0%}"
    return f"Lex: {tfidf:.0%}"
display_df["NLP Match"] = display_df.apply(format_nlp, axis=1)

display_df["Experience"] = display_df["experience_years"].apply(lambda y: f"{y:.1f} yr" if y == 1 else f"{y:.1f} yrs")

def format_edu(row):
    deg = row.get("education_degree", "None")
    fields = row.get("education_fields", "")
    if deg == "None":
        return "None"
    if fields:
        first_field = fields.split(",")[0].strip()
        major_lower = first_field.lower()
        if "computer science" in major_lower:
            major = "CS"
        elif "data science" in major_lower:
            major = "DS"
        elif "statistics" in major_lower:
            major = "Stats"
        elif "mathematics" in major_lower:
            major = "Math"
        elif "business administration" in major_lower:
            major = "MBA"
        elif "engineering" in major_lower:
            major = "Eng"
        else:
            major = first_field.title()
        return f"{deg} ({major})"
    return deg
display_df["Education"] = display_df.apply(format_edu, axis=1)

display_df = display_df.rename(columns={
    "rank": "Rank",
    "candidate_name": "Candidate",
    "shortlisted": "shortlisted"
})

display_cols = ["Rank", "Candidate", "Overall", "Skills", "NLP Match", "Experience", "Education", "shortlisted"]

def highlight_shortlist(row):
    color = "background-color: #d4edda; color: #155724;" if row["shortlisted"] else ""
    return [color] * len(row)

st.dataframe(
    display_df[display_cols].style.apply(highlight_shortlist, axis=1),
    use_container_width=True,
    hide_index=True,
    column_order=["Rank", "Candidate", "Overall", "Skills", "NLP Match", "Experience", "Education"]
)

# ===== CHART WITH PROPER SCALE =====
st.subheader("📈 Score Distribution")

df_plot = df.sort_values("final_score", ascending=True)

fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    y=df_plot["candidate_name"],
    x=df_plot["final_score"],
    orientation="h",
    marker_color=['#28a745' if x else '#ffc107' for x in df_plot["shortlisted"]],
    text=[f"{s:.1f}" for s in df_plot["final_score"]],
    textposition="outside",
))
fig_bar.update_layout(
    xaxis=dict(range=[0, 100]),
    title="Score Range: 0-100",
    xaxis_title="Score",
    yaxis_title="",
    height=max(400, len(df)*35),
    showlegend=False,
    margin=dict(l=150)
)
st.plotly_chart(fig_bar, use_container_width=True)

# ===== EXPORT OPTIONS =====
st.divider()
col_csv, col_json = st.columns(2)

with col_csv:
    csv_data = df.to_csv(index=False)
    st.download_button(
        label=f"📥 Download All {len(df)} Candidates (CSV)",
        data=csv_data,
        file_name="ranked_candidates.csv",
        mime="text/csv",
        use_container_width=True,
    )

with col_json:
    json_data = df.to_json(orient="records", indent=2)
    st.download_button(
        label=f"📥 Download All {len(df)} Candidates (JSON)",
        data=json_data,
        file_name="ranked_candidates.json",
        mime="application/json",
        use_container_width=True,
    )

st.divider()

# ===== CANDIDATE DETAILS & EXPLANATION =====
st.subheader("🔍 Candidate Details & AI Explanation")
name = st.selectbox("Select candidate", df["candidate_name"].tolist(), key="cand_detail")
cand = df[df["candidate_name"] == name].iloc[0]

col1, col2 = st.columns([2, 1])
with col1:
    st.markdown("### 💡 AI Recruiter Explanation")
    if cand.get("explanation"):
        st.info(cand["explanation"])
    else:
        st.caption("(No explanation available)")
    
    st.markdown("### ✅ Skill Matching Analysis")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Required Skills Matched:**")
        st.caption(cand.get("required_skills_matched", "—") or "—")
    with c2:
        st.markdown("**Missing Required:**")
        st.caption(cand.get("required_skills_missing", "—") or "—")
    
    c3, c4 = st.columns(2)
    with c3:
        st.markdown("**Preferred Skills Matched:**")
        st.caption(cand.get("preferred_skills_matched", "—") or "—")
    with c4:
        st.markdown("**Missing Preferred:**")
        st.caption(cand.get("preferred_skills_missing", "—") or "—")

with col2:
    st.markdown("### 📊 Score Breakdown")
    st.metric("Overall Score", f"{cand['final_score']:.1f}/100")
    st.metric("Required Skills Coverage", f"{cand.get('required_skill_coverage', 0):.1%}")
    st.metric("Preferred Skills Coverage", f"{cand.get('preferred_skill_coverage', 0):.1%}")
    st.metric("TF-IDF Similarity", f"{cand.get('tfidf_similarity', 0):.1%}")
    st.metric("Semantic Similarity", f"{cand.get('semantic_similarity', 0):.1%}")
    st.metric("Experience (years)", f"{cand.get('experience_years', 0):.1f}")
    st.metric("Education Match", f"{cand.get('education_score', 0):.1%}")
    st.markdown(f"**Degree:** {cand.get('education_degree', 'None')}")
    st.markdown(f"**Major/Field:** {cand.get('education_fields', 'None')}")
    shortlist_status = "✅ **Shortlisted**" if cand["shortlisted"] else "⏸️ Not Shortlisted"
    st.markdown(shortlist_status)

st.divider()

# ===== CANDIDATE COMPARISON =====
st.subheader("⚖️ Compare Candidates")
comp_names = st.multiselect("Select 2-3 candidates to compare", df["candidate_name"].tolist(), max_selections=3, key="compare")

if len(comp_names) >= 2:
    comp_df = df[df["candidate_name"].isin(comp_names)].set_index("candidate_name")
    
    # Map column names to readable labels for the radar chart
    radar_metrics = {
        "required_skill_coverage": "Req Skills Match",
        "preferred_skill_coverage": "Pref Skills Match",
        "tfidf_similarity": "Keyword Match",
        "semantic_similarity": "Semantic Match",
        "education_score": "Education Match"
    }
    
    cats = [c for c in radar_metrics.keys() if c in comp_df.columns]
    cat_labels = [radar_metrics[c] for c in cats]
    
    if cats:
        fig = go.Figure()
        for n in comp_names:
            vals = comp_df.loc[n, cats].fillna(0).tolist()
            fig.add_trace(go.Scatterpolar(r=vals+[vals[0]], theta=cat_labels+[cat_labels[0]], fill="toself", name=n))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 1])), height=450)
        st.plotly_chart(fig, use_container_width=True)
        
        # Display the comparison table with cleaner column names
        compare_cols = ["final_score", "experience_years"] + cats
        compare_df = comp_df[compare_cols].T
        
        # Rename index for the display table
        rename_dict = {
            "final_score": "Final Score",
            "experience_years": "Experience (Years)"
        }
        rename_dict.update(radar_metrics)
        compare_df = compare_df.rename(index=rename_dict)
        
        st.dataframe(compare_df, use_container_width=True)
else:
    st.caption("📌 Select 2+ candidates to compare")
