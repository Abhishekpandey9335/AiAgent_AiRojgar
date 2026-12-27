"""Shared vocabulary: used by the data generator, query parser and resume parser."""

# role -> (core skills, extra skills)
ROLES = {
    "Java Developer": (["Java", "Spring Boot", "SQL"], ["Hibernate", "Microservices", "REST API", "Git", "Docker"]),
    "Full Stack Developer": (["JavaScript", "React", "SQL"], ["Node.js", "Java", "Spring Boot", "HTML", "CSS", "MongoDB", "Git"]),
    "Backend Developer": (["REST API", "SQL", "Git"], ["Java", "Python", "Django", "Node.js", "PostgreSQL", "Redis", "Docker"]),
    "Frontend Developer": (["JavaScript", "React", "CSS"], ["HTML", "TypeScript", "Next.js", "Tailwind CSS", "Git"]),
    "Python Developer": (["Python", "Django", "SQL"], ["Flask", "FastAPI", "REST API", "PostgreSQL", "Git"]),
    "AI/ML Engineer": (["Python", "Machine Learning", "Deep Learning"], ["TensorFlow", "PyTorch", "NLP", "LLM", "SQL"]),
    "GenAI Engineer": (["Python", "LLM", "LangChain"], ["RAG", "NLP", "FastAPI", "Docker", "AWS"]),
    "Data Analyst": (["SQL", "Excel", "Power BI"], ["Python", "Tableau", "Statistics", "Pandas"]),
    "Data Scientist": (["Python", "Machine Learning", "Statistics"], ["SQL", "Pandas", "NLP", "Deep Learning"]),
    "DevOps Engineer": (["Linux", "Docker", "AWS"], ["Kubernetes", "Jenkins", "Git", "Python", "Azure"]),
    "QA Engineer": (["Testing", "Selenium", "SQL"], ["Java", "Python", "Postman", "Git", "Jenkins"]),
    "Android Developer": (["Java", "Android", "Kotlin"], ["REST API", "Firebase", "SQL", "Git"]),
}
SKILLS = sorted({s for core, extra in ROLES.values() for s in core + extra} | {"DSA", "C++"})
CITIES = ["Bengaluru", "Hyderabad", "Pune", "Noida", "Gurugram", "Chennai", "Mumbai",
          "Delhi", "Lucknow", "Jaipur", "Indore", "Kolkata", "Ahmedabad", "Varanasi", "Remote"]
SKILL_ALIASES = {
    "Spring Boot": ["spring boot", "springboot"], "Node.js": ["node.js", "nodejs", "node js"],
    "React": ["react", "react.js", "reactjs"], "REST API": ["rest api", "rest apis", "restful"],
    "LLM": ["llm", "llms", "large language model"], "Machine Learning": ["machine learning", "ml"],
    "DSA": ["dsa", "data structures"], "Testing": ["testing", "manual testing"],
}
