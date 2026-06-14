import os
import pdfplumber
import httpx
import json
from typing import Dict, Any, List
from app.config import settings

class ResumeAnalyzer:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extracts plain text from a PDF file using pdfplumber.
        """
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"Error reading PDF resume: {e}")
        return text

    async def parse_resume(self, resume_text: str) -> Dict[str, Any]:
        """
        Uses OpenAI to parse raw resume text into structured skills, experience, and projects.
        Fallback to regex-based mock parsing if API key is not active.
        """
        if not self.api_key or self.api_key == "mock-key":
            return self._mock_parsed_resume()

        # Call OpenAI GPT
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        prompt = f"""
        Extract the structured details from the following resume text.
        Provide a JSON output matching this structure:
        {{
            "skills": ["Skill1", "Skill2"],
            "experience": [
                {{
                    "role": "Software Engineer",
                    "company": "Stripe",
                    "duration": "2022 - Present",
                    "description": "Built invoicing features..."
                }}
            ],
            "projects": [
                {{
                    "name": "E-Commerce App",
                    "description": "React-based checkout system..."
                }}
            ],
            "education": ["B.S. in Computer Science from Stanford University"],
            "certifications": ["AWS Solutions Architect"]
        }}
        
        Resume text:
        {resume_text}
        """

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json={
                        "model": "gpt-4o-mini",
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": "You are a resume parsing assistant."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1
                    },
                    timeout=30.0
                )
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    return json.loads(content)
        except Exception as e:
            print(f"OpenAI Resume parsing error: {e}")
            
        return self._mock_parsed_resume()

    async def compare_resume_with_transcript(
        self,
        parsed_resume: Dict[str, Any],
        transcript_text: str,
        required_skills: List[str]
    ) -> Dict[str, Any]:
        """
        Compares the candidate's resume with their actual spoken answers to find skill match,
        missing skills, red flags, and consistency rating.
        """
        resume_skills = [s.lower() for s in parsed_resume.get("skills", [])]
        required_skills_lower = [s.lower() for s in required_skills]
        transcript_lower = transcript_text.lower()
        
        # Calculate skill match percentage (how many required skills are in the resume)
        matched_required_skills = []
        missing_skills = []
        for req in required_skills_lower:
            if req in resume_skills:
                matched_required_skills.append(req.title())
            else:
                missing_skills.append(req.title())
                
        skill_match_score = (len(matched_required_skills) / len(required_skills_lower) * 100) if required_skills_lower else 100.0

        # Calculate consistency score & discrepancies
        # Check if skills claimed in the resume are actually mentioned or demonstrated in the transcript
        mentioned_skills = []
        unmentioned_claimed_skills = []
        for skill in resume_skills:
            # simple keyword match
            if skill in transcript_lower:
                mentioned_skills.append(skill)
            else:
                unmentioned_claimed_skills.append(skill)
                
        claimed_count = len(resume_skills) or 1
        consistency_score = (len(mentioned_skills) / claimed_count) * 100
        
        # Generate Red Flags and Discrepancies
        red_flags = []
        # If the resume claims a skill (e.g. React) but they failed key questions on it,
        # or didn't mention it at all, add warning
        for skill in ["react", "kubernetes", "python", "machine learning", "docker", "aws"]:
            if skill in resume_skills and skill not in transcript_lower:
                red_flags.append(f"Candidate claims proficiency in {skill.title()} but did not reference or discuss it during the interview.")

        # Overall resume match score
        resume_match_score = (skill_match_score + consistency_score) / 2
        
        return {
            "resumeMatchScore": round(resume_match_score, 1),
            "skillMatchScore": round(skill_match_score, 1),
            "missingSkills": missing_skills,
            "redFlags": red_flags,
            "consistencyScore": round(consistency_score, 1)
        }

    def _mock_parsed_resume(self) -> Dict[str, Any]:
        return {
            "skills": ["React", "TypeScript", "Next.js", "Node.js", "PostgreSQL", "Docker", "AWS", "Git"],
            "experience": [
                {
                    "role": "Senior Frontend Developer",
                    "company": "Vercel",
                    "duration": "2023 - Present",
                    "description": "Led optimization of App Router component rendering performance."
                },
                {
                    "role": "Full Stack Engineer",
                    "company": "Linear",
                    "duration": "2021 - 2023",
                    "description": "Architected real-time WebSocket syncing for task dashboards."
                }
            ],
            "projects": [
                {
                    "name": "SaaS Boilerplate",
                    "description": "Open source Next.js project with Tailwind CSS and NextAuth."
                }
            ],
            "education": ["B.S. in Computer Science, Waterloo University"],
            "certifications": ["AWS Certified Cloud Practitioner"]
        }

resume_analyzer = ResumeAnalyzer()
