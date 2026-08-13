import os
from pathlib import Path
import docx
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

resumes_data = [
    {
        "filename": "candidate_arjun_mehta.txt",
        "format": "txt",
        "name": "Arjun Mehta",
        "text": """Arjun Mehta
Software Engineer

SUMMARY
Backend software engineer with 3 years of experience in backend development.

SKILLS
Java, SQL, Python, Git, Spring Boot, REST APIs

EXPERIENCE
Software Engineer, FinServe Technologies (2021 - Present)
- Developed REST APIs using Java and Spring Boot for a payments platform.
- Wrote SQL queries for reporting and reconciliation.
- 3 years of experience in software development.

EDUCATION
B.E. in Information Technology, Pune University (2020)"""
    },
    {
        "filename": "candidate_neha_verma.txt",
        "format": "txt",
        "name": "Neha Verma",
        "text": """Neha Verma
Data Scientist

SUMMARY
Data Scientist with 4 years of experience in predictive modeling and analytics.

SKILLS
Python, machine learning, sql, scikit-learn, pandas, git, statistics, R, data analysis

EXPERIENCE
Data Scientist, InsightTech (2020 - Present)
- Built predictive models using Python and scikit-learn.
- Performed statistical data analysis on large datasets using pandas and SQL.
- 4 years of experience in data science roles.

EDUCATION
M.Tech in Computer Science, IIT Bombay (2020)"""
    },
    {
        "filename": "candidate_priya_sharma.txt",
        "format": "txt",
        "name": "Priya Sharma",
        "text": """Priya Sharma
Machine Learning Engineer

SUMMARY
Machine Learning Engineer with 5 years of experience building and deploying scalable AI systems.

SKILLS
Python, machine learning, sql, scikit-learn, pandas, git, deep learning, pytorch, tensorflow, nlp, docker, aws, mlops, airflow

EXPERIENCE
Lead ML Engineer, AI Solutions Corp (2019 - Present)
- Developed deep learning models using PyTorch and TensorFlow for NLP applications.
- Created robust MLOps pipelines using Docker, AWS, and Airflow.
- 5 years of experience in machine learning and software engineering.

EDUCATION
PhD in Data Science, IISc Bangalore (2019)"""
    },
    {
        "filename": "candidate_rohit_das.txt",
        "format": "txt",
        "name": "Rohit Das",
        "text": """Rohit Das
Product Manager

SUMMARY
Product Manager with 6 years of experience leading agile software teams.

SKILLS
Product Management, Agile, Scrum, Jira, SQL, Communication, Project Management

EXPERIENCE
Product Manager, SoftCorp (2018 - Present)
- Led cross-functional product teams to deliver high-quality software.
- Defined product roadmap and requirements using Jira and Scrum methodologies.
- 6 years of experience in product management.

EDUCATION
MBA, Business Administration, IIM Ahmedabad (2018)"""
    },
    {
        "filename": "candidate_sara_khan.txt",
        "format": "txt",
        "name": "Sara Khan",
        "text": """Sara Khan
Frontend Developer

SUMMARY
Frontend Developer with 2 years of experience building responsive web interfaces.

SKILLS
HTML, CSS, JavaScript, React, Git, Python (basic), Web Design

EXPERIENCE
Frontend Developer, WebDesigns Ltd (2022 - Present)
- Built responsive UI components using React and CSS.
- Collaborated with design and backend teams using Git.
- 2 years of experience in frontend development.

EDUCATION
B.S. in Computer Science, Delhi University (2022)"""
    },
    {
        "filename": "candidate_vikram_singh.docx",
        "format": "docx",
        "name": "Vikram Singh",
        "text": """Vikram Singh
Senior MLOps Engineer

SUMMARY
Senior MLOps Engineer with 6 years of experience in automating and monitoring ML pipelines.

SKILLS
Python, SQL, Git, Docker, AWS, MLOps, Airflow, Kubernetes, CI/CD, Linux

EXPERIENCE
Senior MLOps Engineer, CloudOps Inc (2018 - Present)
- Automated deployment of ML models on AWS using Docker and Kubernetes.
- Orchestrated complex workflows with Airflow and monitored pipeline health.
- 6 years of experience in infrastructure and MLOps.

EDUCATION
Master's in Computer Science, BITS Pilani (2018)"""
    },
    {
        "filename": "candidate_ananya_rao.docx",
        "format": "docx",
        "name": "Ananya Rao",
        "text": """Ananya Rao
NLP Research Scientist

SUMMARY
Research Scientist with 3 years of experience specializing in natural language processing and deep learning.

SKILLS
Python, machine learning, PyTorch, nlp, deep learning, scikit-learn, pandas, git, transformers, BERT

EXPERIENCE
NLP Researcher, LanguageTech (2021 - Present)
- Trained state-of-the-art NLP models using PyTorch and transformers.
- Evaluated models using scikit-learn and preprocessed text using pandas.
- 3 years of experience in computational linguistics and deep learning.

EDUCATION
PhD in Computational Linguistics, JNU Delhi (2021)"""
    },
    {
        "filename": "candidate_kabir_sharma.docx",
        "format": "docx",
        "name": "Kabir Sharma",
        "text": """Kabir Sharma
Junior Python Developer

SUMMARY
Junior software engineer with 1 year of experience building python scripts.

SKILLS
Python, Git, SQL, Flask, HTML, Linux

EXPERIENCE
Junior Developer, DevShack (2023 - Present)
- Built REST endpoints using Flask and wrote SQL queries.
- Maintained backend scripts and code repositories using Git.
- 1 year of experience as a software developer.

EDUCATION
B.Tech in Computer Science and Engineering, IP University (2023)"""
    },
    {
        "filename": "candidate_tanvi_patel.docx",
        "format": "docx",
        "name": "Tanvi Patel",
        "text": """Tanvi Patel
Business Analyst

SUMMARY
Business Analyst with 4 years of experience analyzing business requirements and workflows.

SKILLS
Excel, Tableau, SQL, Business Analysis, Communication, Agile

EXPERIENCE
Business Analyst, FinCorp (2020 - Present)
- Gathered requirements from stakeholders and documented user stories.
- Analyzed financial data using SQL and Excel.
- 4 years of experience in business analysis.

EDUCATION
Bachelor in Business Administration, NMIMS Mumbai (2020)"""
    },
    {
        "filename": "candidate_amit_kumar.pdf",
        "format": "pdf",
        "name": "Amit Kumar",
        "text": """Amit Kumar
Software Engineer

SUMMARY
Backend developer with 3 years of experience building scalable applications.

SKILLS
Python, Java, SQL, Git, Linux, docker, pandas

EXPERIENCE
Software Engineer, TechSystems (2021 - Present)
- Wrote backend APIs and services using Python and Java.
- Managed relational databases using SQL and version control using Git.
- 3 years of experience in software engineering.

EDUCATION
Bachelor's in Electronics and Communication Engineering, DTU (2020)"""
    },
    {
        "filename": "candidate_rhea_nair.pdf",
        "format": "pdf",
        "name": "Rhea Nair",
        "text": """Rhea Nair
Data Engineer

SUMMARY
Data Engineer with 4 years of experience building data pipelines and ETL processes.

SKILLS
Python, SQL, Airflow, AWS, Docker, pandas, Git, Spark, Scala

EXPERIENCE
Data Engineer, DataFlow Partners (2020 - Present)
- Designed and implemented data pipelines using Airflow and AWS.
- Standardized data schemas using pandas and SQL.
- 4 years of experience in data engineering.

EDUCATION
Master's in Computer Science, IIIT Hyderabad (2020)"""
    },
    {
        "filename": "candidate_sidharth_malhotra.pdf",
        "format": "pdf",
        "name": "Sidharth Malhotra",
        "text": """Sidharth Malhotra
Fresh Graduate

SUMMARY
Aspiring software engineer with 0 years of experience, passionate about programming.

SKILLS
Python, Java, C++, SQL, Git, HTML, CSS

EXPERIENCE
Graduate Intern, CodeCraft (Summer 2023)
- Assisted with coding, testing, and debugging simple python applications.
- Learned git-based collaboration and SQL querying.
- 0 years of experience (fresh graduate).

EDUCATION
Bachelor's in Computer Science, VIT Vellore (2024)"""
    },
    {
        "filename": "candidate_isha_sen.pdf",
        "format": "pdf",
        "name": "Isha Sen",
        "text": """Isha Sen
Statistical Analyst

SUMMARY
Quantitative Analyst with 2 years of experience in data analysis.

SKILLS
Python, R, pandas, statistics, scikit-learn, SQL, Excel

EXPERIENCE
Statistical Analyst, BioStats Lab (2022 - Present)
- Performed statistical modeling and data cleaning using pandas and R.
- Built predictive models using scikit-learn.
- 2 years of experience in statistical analysis.

EDUCATION
Master's in Statistics, Calcutta University (2022)"""
    },
    {
        "filename": "candidate_kunal_kapoor.docx",
        "format": "docx",
        "name": "Kunal Kapoor",
        "text": """Kunal Kapoor
Systems Engineer

SUMMARY
Systems Engineer with 5 years of experience managing Linux infrastructure.

SKILLS
Linux, Bash, Git, AWS, Networking, Security, Python (basic)

EXPERIENCE
System Administrator, NetOps (2019 - Present)
- Maintained Linux servers and cloud infrastructure on AWS.
- Wrote Bash scripts and basic Python utilities to automate sysadmin tasks.
- 5 years of experience in systems administration.

EDUCATION
B.Sc. in Physics, Delhi University (2019)"""
    }
]

def main():
    dest_dir = Path(__file__).resolve().parent / "sample_resumes"
    dest_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Generating 14 sample resumes in '{dest_dir}'...")
    
    for item in resumes_data:
        file_path = dest_dir / item["filename"]
        fmt = item["format"]
        text = item["text"]
        
        if fmt == "txt":
            file_path.write_text(text, encoding="utf-8")
            print(f"Generated TXT: {item['filename']}")
        elif fmt == "docx":
            doc = docx.Document()
            # Split text by double newlines to make paragraphs
            for part in text.split("\n\n"):
                doc.add_paragraph(part.replace("\n", " "))
            doc.save(str(file_path))
            print(f"Generated DOCX: {item['filename']}")
        elif fmt == "pdf":
            doc = SimpleDocTemplate(str(file_path), pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            # Split text by double newlines
            for part in text.split("\n\n"):
                cleaned_text = part.replace("\n", "<br/>")
                p = Paragraph(cleaned_text, styles["BodyText"])
                story.append(p)
                story.append(Spacer(1, 12))
            doc.build(story)
            print(f"Generated PDF: {item['filename']}")
            
    print("All sample resumes generated successfully!")

if __name__ == "__main__":
    main()
