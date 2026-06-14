import re
from typing import Dict, Any, List
from app.config import settings

class BehaviorAnalyzer:
    def __init__(self):
        # Common verbal filler words
        self.filler_words = ["um", "uh", "ah", "like", "you know", "basically", "actually", "so yeah"]

    def analyze_cheating(
        self,
        transcript_segment: Dict[str, Any],
        previous_segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Analyzes a single transcript segment for cheating warning indicators:
        - SUSPICIOUS_PAUSE: Gap between interviewer's question ending and candidate starting.
        - COMPLEXITY_SHIFT: Sudden change in language style/syntax complexity compared to previous answers.
        - READING_PATTERN: Overly book-like, monotonic structure.
        - COPY_PASTE: Word-for-word copy of standard textbook answers.
        """
        flags = []
        text = transcript_segment.get("text", "")
        text_lower = text.lower()
        speaker_role = transcript_segment.get("speakerRole", "CANDIDATE")
        
        if speaker_role != "CANDIDATE" or not text:
            return flags

        # 1. Suspicious Pause Detection
        # Check time gap between last interviewer segment and this segment
        if previous_segments:
            last_interviewer = next(
                (s for s in reversed(previous_segments) if s["speakerRole"] == "INTERVIEWER"),
                None
            )
            if last_interviewer:
                gap = transcript_segment["startTime"] - last_interviewer["endTime"]
                if gap > 12.0: # Pause of more than 12 seconds
                    flags.append({
                        "type": "SUSPICIOUS_PAUSE",
                        "description": f"Long silence of {round(gap, 1)} seconds before starting the response. Candidate might be researching online or reading assistance prompts.",
                        "timestamp": transcript_segment["startTime"],
                        "confidence": 75.0
                    })

        # 2. Reading Pattern Detection
        # Reading patterns are marked by lack of filler words, complete formal sentences,
        # and standard tutorial phrases like "it is defined as", "we can refer to", "crucial aspect of".
        formal_markers = ["furthermore", "consequently", "specifically", "refer to the database as", "it is important to note that"]
        marker_count = sum(1 for marker in formal_markers if marker in text_lower)
        word_count = len(text.split())
        
        # If the candidate speaks formally, with no typical filler words and uses formal markers in a short response
        has_fillers = any(filler in text_lower for filler in self.filler_words)
        if word_count > 30 and not has_fillers and marker_count >= 2:
            flags.append({
                "type": "READING_PATTERN",
                "description": "The response language is highly structured and lacks natural speech patterns/fillers. Might be reading from prepared notes or a generator.",
                "timestamp": transcript_segment["startTime"],
                "confidence": 60.0
            })

        # 3. Complexity Shift Detection
        # Check average word length and complexity compared to prior responses
        candidate_prev = [s for s in previous_segments if s["speakerRole"] == "CANDIDATE" and s.get("text")]
        if candidate_prev:
            prev_word_lengths = []
            for s in candidate_prev:
                words = s["text"].split()
                if words:
                    prev_word_lengths.append(sum(len(w) for w in words) / len(words))
            
            if prev_word_lengths:
                avg_prev_length = sum(prev_word_lengths) / len(prev_word_lengths)
                current_words = text.split()
                avg_curr_length = sum(len(w) for w in current_words) / len(current_words) if current_words else 0
                
                # If word complexity increases by 50% suddenly (using much longer words)
                if avg_curr_length > avg_prev_length * 1.5 and len(current_words) > 20:
                    flags.append({
                        "type": "COMPLEXITY_SHIFT",
                        "description": "Sudden increase in vocabulary complexity and technical phrasing. Potential external assistance.",
                        "timestamp": transcript_segment["startTime"],
                        "confidence": 65.0
                    })

        # 4. Copy-Paste / Robotic Textbook Detection
        # Look for phrases that match standard wikipedia or developer documentation word-for-word
        bookish_phrases = [
            "is a programming language that", "is a software framework for", 
            "designed by google team working", "the primary goal of this platform",
            "according to the official documentation"
        ]
        for phrase in bookish_phrases:
            if phrase in text_lower:
                flags.append({
                    "type": "COPY_PASTE",
                    "description": f"Robotic textbook styling matched standard definition: '{phrase}'.",
                    "timestamp": transcript_segment["startTime"],
                    "confidence": 70.0
                })

        return flags

    def analyze_communication(self, segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyzes the complete candidate transcripts to compute communication parameters.
        """
        cand_segments = [s for s in segments if s["speakerRole"] == "CANDIDATE" and s.get("text")]
        if not cand_segments:
            return {
                "confidence": 5.0,
                "speechQuality": 5.0,
                "fillersUsed": [],
                "clarity": 5.0,
                "professionalism": 5.0,
                "grammar": 5.0,
                "overallCommScore": 5.0
            }

        full_text = " ".join(s["text"] for s in cand_segments).lower()
        
        # Count filler words
        detected_fillers = {}
        for filler in self.filler_words:
            count = len(re.findall(rf"\b{filler}\b", full_text))
            if count > 0:
                detected_fillers[filler] = count

        total_words = len(full_text.split()) or 1
        total_fillers = sum(detected_fillers.values())
        filler_density = (total_fillers / total_words) * 100

        # Scoring heuristics based on filler density and text parameters
        # Lower filler density -> Higher clarity and speech quality
        if filler_density > 8.0:
            speech_quality = 4.5
            clarity = 5.0
            confidence = 5.5
        elif filler_density > 4.0:
            speech_quality = 7.0
            clarity = 7.5
            confidence = 7.0
        else:
            speech_quality = 9.0
            clarity = 9.2
            confidence = 8.8

        # Professionalism deduction if slang or informal words are used
        professionalism = 8.5
        slangs = ["gonna", "wanna", "stuff", "dunno", "basically", "kinda"]
        for slang in slangs:
            if slang in full_text:
                professionalism -= 0.5
        professionalism = max(professionalism, 4.0)

        # Grammar simulation (higher with structured text)
        grammar = 8.5 if total_words > 100 else 7.0

        overall = (confidence + speech_quality + clarity + professionalism + grammar) / 5

        # Return list of top filler words detected
        sorted_fillers = sorted(detected_fillers.items(), key=lambda x: x[1], reverse=True)
        fillers_list = [f"{name} ({count}x)" for name, count in sorted_fillers[:4]]

        return {
            "confidence": round(confidence, 1),
            "speechQuality": round(speech_quality, 1),
            "fillersUsed": fillers_list,
            "clarity": round(clarity, 1),
            "professionalism": round(professionalism, 1),
            "grammar": round(grammar, 1),
            "overallCommScore": round(overall, 1)
        }

behavior_analyzer = BehaviorAnalyzer()
