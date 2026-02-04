"""
Scoring Engine that combines AI analysis into final candidate scores.
"""
from typing import Dict, Any, List


class ScoringEngine:
    """Calculate weighted scores from AI analysis."""
    
    # Scoring weights
    WEIGHTS = {
        "skills": 0.40,
        "communication": 0.25,
        "sentiment": 0.15,
        "red_flags": 0.20
    }
    
    def calculate_overall_score(self, analysis: Dict[str, Any]) -> float:
        """
        Calculate overall candidate score from analysis.
        
        Args:
            analysis: Complete analysis from AnalysisService
            
        Returns:
            Overall score 1-100
        """
        scores = {
            "skills": self._calculate_skills_score(analysis.get("skills_analysis", {})),
            "communication": analysis.get("communication_score", 50),
            "sentiment": self._calculate_sentiment_score(analysis.get("sentiment_analysis", {})),
            "red_flags": self._calculate_red_flag_penalty(analysis.get("red_flags", []))
        }
        
        weighted_score = sum(
            scores[key] * self.WEIGHTS[key]
            for key in self.WEIGHTS
        )
        
        return round(min(100, max(1, weighted_score)), 1)
    
    def _calculate_skills_score(self, skills_analysis: Dict[str, Any]) -> float:
        """Calculate normalized skills score (1-100)."""
        if not skills_analysis:
            return 50.0
        
        total_score = sum(
            skill_data.get("score", 3) 
            for skill_data in skills_analysis.values()
        )
        avg_score = total_score / len(skills_analysis)  # 1-5 scale
        
        # Convert to 1-100 scale
        return (avg_score - 1) * 25  # Maps 1-5 to 0-100
    
    def _calculate_sentiment_score(self, sentiment: Dict[str, Any]) -> float:
        """Calculate sentiment score (1-100)."""
        if not sentiment:
            return 50.0
        
        base_score = 50.0
        
        # Overall sentiment modifier
        overall = sentiment.get("overall", "neutral")
        if overall == "positive":
            base_score += 20
        elif overall == "negative":
            base_score -= 20
        
        # Confidence and enthusiasm boost
        confidence = sentiment.get("confidence_level", 0.5)
        enthusiasm = sentiment.get("enthusiasm", 0.5)
        
        base_score += (confidence - 0.5) * 20  # -10 to +10
        base_score += (enthusiasm - 0.5) * 20  # -10 to +10
        
        # Hesitation penalty
        hesitations = len(sentiment.get("hesitation_indicators", []))
        base_score -= min(hesitations * 5, 15)  # Max -15 for hesitations
        
        return max(0, min(100, base_score))
    
    def _calculate_red_flag_penalty(self, red_flags: List[str]) -> float:
        """Calculate score with red flag penalties (higher is better)."""
        base_score = 100.0
        penalty_per_flag = 15
        
        total_penalty = len(red_flags) * penalty_per_flag
        return max(0, base_score - total_penalty)
    
    def get_score_breakdown(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Get detailed score breakdown for display."""
        return {
            "skills_score": self._calculate_skills_score(analysis.get("skills_analysis", {})),
            "communication_score": analysis.get("communication_score", 50),
            "sentiment_score": self._calculate_sentiment_score(analysis.get("sentiment_analysis", {})),
            "red_flag_score": self._calculate_red_flag_penalty(analysis.get("red_flags", [])),
            "weights": self.WEIGHTS,
            "overall_score": self.calculate_overall_score(analysis)
        }


scoring_engine = ScoringEngine()
