import re
from typing import Dict, Any, List
from app.config import settings

class SpeakerIdentificationEngine:
    def __init__(self):
        pass

    def calculate_confidence(
        self,
        candidate_name: str,
        candidate_email: str,
        resume_skills: List[str],
        segments: List[Dict[str, Any]],
        participant_emails: Dict[str, str] = None # Mapping of speakerTag to email if available
    ) -> Dict[str, Any]:
        """
        Calculates the candidate & interviewer confidence scores for each speaker tag (e.g. SPEAKER_00, SPEAKER_01).
        
        Returns:
            Dict mapping speaker tags to candidate/interviewer confidence percentages.
            Example:
            {
                "candidate_tag": "SPEAKER_00",
                "interviewer_tag": "SPEAKER_01",
                "scores": {
                    "SPEAKER_00": {"candidate": 92.5, "interviewer": 7.5},
                    "SPEAKER_01": {"candidate": 10.0, "interviewer": 90.0}
                }
            }
        """
        # Collect all unique speaker tags
        speaker_tags = list(set(seg["speakerTag"] for seg in segments))
        if not speaker_tags:
            return {
                "candidate_tag": "UNKNOWN",
                "interviewer_tag": "UNKNOWN",
                "scores": {}
            }
            
        if len(speaker_tags) == 1:
            tag = speaker_tags[0]
            return {
                "candidate_tag": tag,
                "interviewer_tag": "UNKNOWN",
                "scores": {
                    tag: {"candidate": 50.0, "interviewer": 50.0}
                }
            }

        # Let's initialize confidence scores for each tag
        # We start with 50/50 base
        scores = {tag: {"candidate": 50.0, "interviewer": 50.0} for tag in speaker_tags}
        
        # We will use a points system that we normalize later
        # candidate_points and interviewer_points
        points = {tag: {"candidate": 0.0, "interviewer": 0.0} for tag in speaker_tags}
        
        # --- Method 1: Email Matching ---
        if participant_emails:
            for tag, email in participant_emails.items():
                if tag in points:
                    if email.lower() == candidate_email.lower():
                        points[tag]["candidate"] += 100.0
                    else:
                        points[tag]["interviewer"] += 50.0

        # --- Method 2: Introduction Detection ---
        # Look for introductions in the first few segments of the interview
        first_segments = sorted(segments, key=lambda s: s["startTime"])[:6]
        candidate_first_name = candidate_name.split()[0] if candidate_name else ""
        
        greeting_patterns = [
            rf"hi\s+{candidate_first_name}",
            rf"hello\s+{candidate_first_name}",
            rf"good\s+morning\s+{candidate_first_name}",
            rf"welcome\s+{candidate_first_name}",
            rf"tell\s+me\s+about\s+yourself",
            rf"introduce\s+yourself",
            rf"can\s+you\s+introduce"
        ]
        
        for idx, seg in enumerate(first_segments):
            text_lower = seg["text"].lower()
            speaker = seg["speakerTag"]
            
            # If Speaker A says a greeting/introduction prompt to candidate name,
            # Speaker A is likely Interviewer, and the next speaker is likely Candidate.
            for pattern in greeting_patterns:
                if re.search(pattern, text_lower):
                    points[speaker]["interviewer"] += 40.0
                    # Give candidate points to the next speaker if they are different
                    if idx + 1 < len(first_segments):
                        next_speaker = first_segments[idx + 1]["speakerTag"]
                        if next_speaker != speaker:
                            points[next_speaker]["candidate"] += 40.0
                    break

        # --- Method 3: Speaking Patterns (Conversational Dynamics) ---
        # Analyze overall talk time (approx by characters or word count)
        # and questions asked (count of sentences ending in '?')
        speaker_word_counts = {tag: 0 for tag in speaker_tags}
        speaker_questions = {tag: 0 for tag in speaker_tags}
        speaker_turns = {tag: 0 for tag in speaker_tags}
        
        for seg in segments:
            tag = seg["speakerTag"]
            text = seg["text"]
            words = text.split()
            speaker_word_counts[tag] += len(words)
            speaker_questions[tag] += text.count("?")
            speaker_turns[tag] += 1

        total_words = sum(speaker_word_counts.values()) or 1
        total_questions = sum(speaker_questions.values()) or 1
        
        for tag in speaker_tags:
            word_ratio = speaker_word_counts[tag] / total_words
            question_ratio = speaker_questions[tag] / total_questions
            
            # Interviewer characteristic: Asks majority of questions, speaks less overall
            # Candidate characteristic: Speaks longer, answers questions
            points[tag]["candidate"] += word_ratio * 60.0
            points[tag]["interviewer"] += question_ratio * 60.0

        # --- Method 4: Resume Content Comparison ---
        # Check if the speaker references skills or experience matching their resume
        if resume_skills:
            for tag in speaker_tags:
                speaker_text = " ".join(seg["text"] for seg in segments if seg["speakerTag"] == tag).lower()
                matches = 0
                for skill in resume_skills:
                    if skill.lower() in speaker_text:
                        matches += 1
                # Boost candidate points proportional to resume matches
                points[tag]["candidate"] += matches * 8.0

        # --- Normalization ---
        # Convert points to percentages (0-100)
        final_scores = {}
        for tag in speaker_tags:
            cand_pts = max(points[tag]["candidate"], 0.1)
            int_pts = max(points[tag]["interviewer"], 0.1)
            total = cand_pts + int_pts
            cand_pct = round((cand_pts / total) * 100, 1)
            int_pct = round(100.0 - cand_pct, 1)
            
            final_scores[tag] = {
                "candidate": cand_pct,
                "interviewer": int_pct
            }
            
        # Classify candidate and interviewer tags based on highest candidate score
        candidate_tag = "UNKNOWN"
        interviewer_tag = "UNKNOWN"
        
        if final_scores:
            sorted_tags = sorted(final_scores.keys(), key=lambda t: final_scores[t]["candidate"], reverse=True)
            candidate_tag = sorted_tags[0]
            if len(sorted_tags) > 1:
                interviewer_tag = sorted_tags[1]
                
        return {
            "candidate_tag": candidate_tag,
            "interviewer_tag": interviewer_tag,
            "scores": final_scores
        }

speaker_id_engine = SpeakerIdentificationEngine()
