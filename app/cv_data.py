CV_DATA = {
    "name": "Your Full Name",
    "title": "Software Engineer",
    "email": "your.email@example.com",
    "phone": "+90 555 000 0000",
    "location": "Istanbul, Turkey",
    "summary": (
        "Passionate software engineer with 3+ years of experience in full-stack "
        "web development, specializing in Python, FastAPI, and React. "
        "Strong background in AI/ML applications and cloud deployment."
    ),
    "education": [
        {
            "degree": "B.Sc. Computer Engineering",
            "university": "Istanbul Technical University",
            "year": "2020-2024",
            "gpa": "3.5/4.0",
        }
    ],
    "experience": [
        {
            "role": "Software Engineer Intern",
            "company": "Tech Company A",
            "period": "June 2023 - September 2023",
            "highlights": [
                "Developed RESTful APIs using Python and FastAPI",
                "Implemented CI/CD pipelines with GitHub Actions",
                "Worked with PostgreSQL and Redis for data management",
            ],
        },
        {
            "role": "Junior Developer",
            "company": "Startup B",
            "period": "October 2023 - Present",
            "highlights": [
                "Built full-stack web applications with React and FastAPI",
                "Integrated OpenAI APIs for intelligent features",
                "Deployed applications on AWS using Docker and Kubernetes",
            ],
        },
    ],
    "skills": {
        "languages": ["Python", "JavaScript", "TypeScript", "SQL"],
        "frameworks": ["FastAPI", "React", "Next.js", "Django"],
        "tools": ["Docker", "Kubernetes", "Git", "GitHub Actions", "AWS"],
        "databases": ["PostgreSQL", "Redis", "SQLite", "MongoDB"],
        "ai_ml": ["OpenAI API", "LangChain", "scikit-learn", "pandas"],
    },
    "languages_spoken": [
        {"language": "Turkish", "level": "Native"},
        {"language": "English", "level": "Advanced (C1)"},
    ],
    "certifications": [
        "AWS Cloud Practitioner",
        "Python Professional Certificate (Meta)",
    ],
    "availability": "Available for interviews Monday-Friday, 10:00-18:00 (GMT+3)",
    "notice_period": "2 weeks",
}


def get_cv_as_text() -> str:
    cv = CV_DATA
    lines = [
        f"# {cv['name']} — {cv['title']}",
        f"Email: {cv['email']} | Phone: {cv['phone']} | Location: {cv['location']}",
        "",
        f"## Summary\n{cv['summary']}",
        "",
        "## Education",
    ]
    for edu in cv["education"]:
        lines.append(f"- {edu['degree']}, {edu['university']} ({edu['year']}) — GPA: {edu['gpa']}")

    lines.append("\n## Experience")
    for exp in cv["experience"]:
        lines.append(f"### {exp['role']} at {exp['company']} ({exp['period']})")
        for h in exp["highlights"]:
            lines.append(f"  - {h}")

    lines.append("\n## Skills")
    for category, items in cv["skills"].items():
        lines.append(f"- {category.replace('_', ' ').title()}: {', '.join(items)}")

    lines.append("\n## Languages")
    for lang in cv["languages_spoken"]:
        lines.append(f"- {lang['language']}: {lang['level']}")

    lines.append("\n## Certifications")
    for cert in cv["certifications"]:
        lines.append(f"- {cert}")

    lines.append(f"\n## Availability\n{cv['availability']}")
    lines.append(f"Notice Period: {cv['notice_period']}")

    return "\n".join(lines)
