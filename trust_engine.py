from blockchain import DataSource

class TrustEngine:
    def __init__(self):
        # Reliability scores mapping based on our precise DataSource enums
        self.source_reliability_scores = {
            DataSource.GOVT: 100,
            DataSource.API: 90,
            DataSource.CSV: 60,
            DataSource.UNKNOWN: 30,
            DataSource.SYSTEM: 100
        }
        
    def calculate_score(self, source: DataSource, transform_count: int, unusual_access_count: int) -> float:
        """
        Trust Score formula:
        Trust Score = (0.5 × Source Reliability) + (0.3 × Data Integrity) + (0.2 × Access Behavior)
        """
        w_source = 0.5
        w_integrity = 0.3
        w_access = 0.2
        
        # 1. Source Reliability (0-100)
        source_score = self.source_reliability_scores.get(source, 50)
        
        # 2. Data Integrity/Transformation (0-100)
        integrity_score = max(0, 100 - (transform_count * 5))
        
        # 3. Access Behavior (0-100)
        access_score = max(0, 100 - (unusual_access_count * 15))
        
        trust_score = (w_source * source_score) + (w_integrity * integrity_score) + (w_access * access_score)
        return min(max(round(trust_score, 2), 0), 100)
        
    def classify_trust(self, score: float) -> str:
        if score >= 80:
            return "High Trust"
        elif score >= 50:
            return "Medium Trust"
        else:
            return "Low Trust"
