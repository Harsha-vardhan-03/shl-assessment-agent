import logging
from typing import List, Tuple, Optional
from app.models import Assessment

logger = logging.getLogger(__name__)


class AssessmentRetriever:
    """Simple keyword-based retriever for SHL assessments"""
    
    def __init__(self):
        self.assessments: List[Assessment] = []
        self.name_index: dict = {}
    
    def build_index(self, assessments: List[Assessment]):
        if not assessments:
            logger.warning("No assessments provided")
            return
        self.assessments = assessments
        self.name_index = {a.name: a for a in assessments}
        logger.info(f"Built index with {len(assessments)} assessments")
    
    def search(self, query: str, k: int = 10) -> List[Tuple[Assessment, float]]:
        if not self.assessments or not query:
            return []
        
        query_lower = query.lower()
        query_words = set(query_lower.split())
        results = []
        
        for assessment in self.assessments:
            score = 0.0
            search_text = f"{assessment.name} {' '.join(assessment.skills or [])} "
            search_text += f"{assessment.description or ''} {' '.join(assessment.job_levels or [])}"
            search_lower = search_text.lower()
            
            name_lower = assessment.name.lower()
            if name_lower in query_lower:
                score += 5.0
            
            name_words = set(name_lower.split())
            matching_name_words = query_words & name_words
            score += len(matching_name_words) * 2.0
            
            if assessment.skills:
                for skill in assessment.skills:
                    if skill.lower() in query_lower:
                        score += 3.0
            
            if assessment.job_levels:
                for level in assessment.job_levels:
                    if level.lower() in query_lower:
                        score += 2.0
            
            if assessment.description:
                desc_words = set(assessment.description.lower().split())
                matching_words = query_words & desc_words
                score += len(matching_words) * 0.5
            
            if score > 0:
                results.append((assessment, score))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:k]
    
    def search_with_filters(self, query: str, context: dict, k: int = 10) -> List[Tuple[Assessment, float]]:
        results = self.search(query, k=k * 2)
        if not results:
            return []
        
        filtered = []
        for assessment, score in results:
            boost = 1.0
            
            # Get test_type value safely
            try:
                test_type_val = assessment.test_type.value
            except AttributeError:
                test_type_val = str(assessment.test_type)
            
            if context.get('test_types'):
                if test_type_val not in context['test_types']:
                    continue
            
            if context.get('level') and assessment.job_levels:
                if context['level'] in assessment.job_levels:
                    boost *= 1.5
            
            if context.get('skills') and assessment.skills:
                matching = set(s.lower() for s in context['skills']) & set(s.lower() for s in assessment.skills)
                if matching:
                    boost *= 1.0 + (0.3 * len(matching))
            
            filtered.append((assessment, score * boost))
        
        filtered.sort(key=lambda x: x[1], reverse=True)
        return filtered[:k]
    
    def get_assessment_by_name(self, name: str) -> Optional[Assessment]:
        return self.name_index.get(name)
    
    def get_catalog_names(self) -> set:
        return set(self.name_index.keys())