import json
import re
import logging
from typing import List, Dict, Optional, Set
from app.models import Assessment, TestType

logger = logging.getLogger(__name__)


class CatalogParser:
    @staticmethod
    def parse_catalog(filepath: str) -> List[Assessment]:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            assessments = []
            
            if isinstance(data, list):
                for item in data:
                    a = CatalogParser._parse_shl_item(item)
                    if a:
                        assessments.append(a)
            
            elif isinstance(data, dict):
                if 'data' in data and 'catalogs' in data['data']:
                    for item in data['data']['catalogs']:
                        a = CatalogParser._parse_shl_item(item)
                        if a:
                            assessments.append(a)
            
            if not assessments:
                logger.warning("No assessments found, using defaults")
                assessments = CatalogParser._get_defaults()
            
            logger.info(f"Parsed {len(assessments)} assessments from catalog")
            return assessments
        except Exception as e:
            logger.error(f"Error parsing catalog: {e}")
            return CatalogParser._get_defaults()
    
    @staticmethod
    def _parse_shl_item(item: Dict) -> Optional[Assessment]:
        name = item.get('name', '')
        if not name:
            return None
        
        url = item.get('link', item.get('url', ''))
        if not url:
            return None
        
        keys = item.get('keys', [])
        keys_str = ' '.join(keys).lower()
        
        if any(w in keys_str for w in ['knowledge', 'skills', 'ability']):
            test_type = TestType.KNOWLEDGE
        elif any(w in keys_str for w in ['personality', 'behavioral']):
            test_type = TestType.PERSONALITY
        elif any(w in keys_str for w in ['cognitive', 'aptitude']):
            test_type = TestType.COGNITIVE
        elif any(w in keys_str for w in ['situational', 'judgment', 'biodata']):
            test_type = TestType.SITUATIONAL
        elif any(w in keys_str for w in ['development', '360']):
            test_type = TestType.DEVELOPMENT
        else:
            name_lower = name.lower()
            if any(w in name_lower for w in ['personality', 'behavioral']):
                test_type = TestType.PERSONALITY
            elif any(w in name_lower for w in ['cognitive', 'aptitude', 'reasoning']):
                test_type = TestType.COGNITIVE
            elif any(w in name_lower for w in ['situational', 'judgment', 'scenario']):
                test_type = TestType.SITUATIONAL
            elif any(w in name_lower for w in ['leadership', 'development', '360']):
                test_type = TestType.DEVELOPMENT
            else:
                test_type = TestType.KNOWLEDGE
        
        job_levels = []
        raw_levels = item.get('job_levels_raw', '')
        if raw_levels and isinstance(raw_levels, str):
            job_levels = [lvl.strip().lower() for lvl in raw_levels.split(',') if lvl.strip()]
        
        if not job_levels and 'job_levels' in item:
            if isinstance(item['job_levels'], list):
                job_levels = [str(l).strip().lower() for l in item['job_levels']]
        
        level_mapping = {
            'entry-level': 'entry', 'graduate': 'entry', 'general population': 'entry',
            'mid-professional': 'mid', 'professional individual contributor': 'mid',
            'manager': 'senior', 'front line manager': 'mid',
            'senior manager': 'senior', 'executive': 'executive', 'director': 'executive',
            'senior professional': 'senior', 'supervisor': 'mid',
        }
        
        mapped_levels = []
        for lvl in job_levels:
            mapped = level_mapping.get(lvl, lvl)
            if mapped not in mapped_levels:
                mapped_levels.append(mapped)
        
        if not mapped_levels:
            mapped_levels = ['entry', 'mid', 'senior']
        
        name_lower = name.lower()
        desc = item.get('description', '').lower()
        skills = []
        
        skill_keywords = {
            'java': ['java', 'programming'],
            'python': ['python', 'programming'],
            'javascript': ['javascript', 'web development'],
            'jquery': ['jquery', 'javascript', 'web development'],
            'sql': ['sql', 'databases'],
            'excel': ['excel', 'spreadsheets', 'microsoft office'],
            'linux': ['linux', 'system administration'],
            'kubernetes': ['kubernetes', 'containers', 'devops'],
            'docker': ['docker', 'containers', 'devops'],
            'react': ['react', 'javascript', 'web development'],
            'angular': ['angular', 'javascript', 'web development'],
            'node': ['node.js', 'javascript'],
            'spring': ['spring', 'java'],
            'django': ['django', 'python'],
            'flask': ['flask', 'python'],
            'aws': ['aws', 'cloud'],
            'azure': ['azure', 'cloud'],
            'management': ['management', 'leadership'],
            'leadership': ['leadership', 'management'],
            'personality': ['personality', 'behavioral'],
            'cognitive': ['cognitive ability', 'problem solving'],
            'communication': ['communication', 'soft skills'],
            'load runner': ['load runner', 'performance testing'],
            '.net': ['.net', 'c#', 'programming'],
            'agile': ['agile', 'scrum', 'testing'],
            'photoshop': ['photoshop', 'adobe', 'design'],
            'accounts': ['accounting', 'accounts', 'finance'],
            'payable': ['accounts payable', 'accounting'],
            'receivable': ['accounts receivable', 'accounting'],
            'mvc': ['mvc', '.net', 'c#'],
            'wcf': ['wcf', '.net'],
            'wpf': ['wpf', '.net'],
            'xaml': ['xaml', '.net'],
            'ado': ['ado.net', '.net', 'databases'],
        }
        
        for keyword, skill_list in skill_keywords.items():
            if keyword in name_lower or keyword in desc:
                skills.extend(skill_list)
        
        if not skills:
            skills = ['general assessment']
        
        duration = None
        raw_duration = item.get('duration_raw', item.get('duration', ''))
        if raw_duration and 'untimed' not in str(raw_duration).lower():
            match = re.search(r'(\d+)', str(raw_duration))
            if match:
                duration = int(match.group(1))
        
        languages = []
        raw_lang = item.get('languages_raw', '')
        if raw_lang and isinstance(raw_lang, str):
            languages = [l.strip() for l in raw_lang.split(',') if l.strip()]
        if not languages and 'languages' in item:
            if isinstance(item['languages'], list):
                languages = item['languages']
        
        return Assessment(
            id=item.get('entity_id', str(hash(name))),
            name=name.strip(),
            url=url.strip(),
            test_type=test_type,
            description=item.get('description', '')[:500],
            job_levels=mapped_levels,
            skills=list(set(skills)),
            duration=duration,
            languages=languages,
            remote_testing=item.get('remote', 'no').lower() == 'yes',
            adaptive_support=item.get('adaptive', 'no').lower() == 'yes'
        )
    
    @staticmethod
    def _get_defaults() -> List[Assessment]:
        return [
            Assessment(id="1", name="Java Programming (New)",
                url="https://www.shl.com/products/product-catalog/view/java-programming-new/",
                test_type=TestType.KNOWLEDGE,
                description="Measures knowledge of Java programming",
                job_levels=["mid", "senior"], skills=["java", "programming"], duration=10),
            Assessment(id="2", name="Microsoft Excel 365 (New)",
                url="https://www.shl.com/products/product-catalog/view/microsoft-excel-365-new/",
                test_type=TestType.KNOWLEDGE,
                description="Measures knowledge of Microsoft Excel 365",
                job_levels=["entry", "mid"], skills=["excel", "spreadsheets", "microsoft office"], duration=10),
            Assessment(id="3", name="OPQ32r",
                url="https://www.shl.com/products/product-catalog/view/opq32r/",
                test_type=TestType.PERSONALITY,
                description="Occupational Personality Questionnaire",
                job_levels=["entry", "mid", "senior", "executive"],
                skills=["personality", "behavioral"], duration=25),
            Assessment(id="4", name="Verify G+",
                url="https://www.shl.com/products/product-catalog/view/verify-gplus/",
                test_type=TestType.COGNITIVE,
                description="General cognitive ability assessment",
                job_levels=["entry", "mid", "senior"],
                skills=["cognitive ability", "problem solving"], duration=30),
            Assessment(id="5", name="Management Scenarios",
                url="https://www.shl.com/products/product-catalog/view/management-scenarios/",
                test_type=TestType.SITUATIONAL,
                description="Managerial Judgement test",
                job_levels=["mid", "senior"],
                skills=["management", "decision making"], duration=None),
        ]


class ContextExtractor:
    TECHNICAL_SKILLS = {
        'java', 'python', 'javascript', 'typescript', 'c++', 'c#', 'ruby', 'go',
        'sql', 'aws', 'azure', 'docker', 'kubernetes', 'react', 'angular',
        'vue', 'node', 'django', 'flask', 'spring', 'git', 'agile', 'scrum',
        'api', 'rest', 'microservices', 'devops', 'excel', 'office', 'word',
        'powerpoint', 'outlook', 'microsoft', 'spreadsheets', 'data analysis',
        'data', 'analyst', 'analytics', 'cloud', 'linux', 'security',
        '.net', 'c#', 'mvc', 'wcf', 'wpf', 'xaml', 'ado.net',
        'photoshop', 'adobe', 'illustrator', 'accounts', 'payable',
        'receivable', 'accounting', 'bookkeeping', 'qa', 'testing',
        'kubernetes', 'load runner', 'jquery', 'aem', 'aerospace'
    }
    
    SOFT_SKILLS = {
        'leadership', 'communication', 'teamwork', 'problem solving',
        'critical thinking', 'creativity', 'time management', 'adaptability',
        'decision making', 'analytical', 'project management', 'presentation',
        'negotiation', 'conflict resolution', 'management', 'planning'
    }
    
    @staticmethod
    def extract_context(conversation_history: List) -> Dict:
        context = {'role': None, 'level': None, 'skills': [], 'test_types': [], 'has_sufficient_info': False}
        
        user_messages = []
        for msg in conversation_history:
            if isinstance(msg, dict) and msg.get('role') == 'user':
                user_messages.append(msg.get('content', ''))
        
        all_text = ' '.join(user_messages).lower()
        
        # Extract role - expanded list
        roles = [
            'developer', 'engineer', 'manager', 'analyst', 'architect', 
            'designer', 'tester', 'lead', 'consultant', 'administrator',
            'data analyst', 'data scientist', 'devops', 'sre', 'scrum master',
            'product manager', 'project manager', 'accountant', 'sales',
            'marketing', 'hr', 'recruiter', 'director',
            'qa engineer', 'qa', 'quality assurance', 'graphic designer',
            'bookkeeper', 'clerk', 'accounting'
        ]
        for role in roles:
            if role in all_text:
                context['role'] = role
                break
        
        # If no role found, infer from keywords
        if not context['role']:
            if any(w in all_text for w in ['excel', 'spreadsheet']):
                context['role'] = 'analyst'
            elif any(w in all_text for w in ['java', 'python', 'javascript', 'coding', 'programming', '.net', 'c#', 'mvc']):
                context['role'] = 'developer'
            elif any(w in all_text for w in ['leadership', 'management']):
                context['role'] = 'manager'
            elif any(w in all_text for w in ['accounts', 'accounting', 'payable', 'receivable', 'bookkeeping']):
                context['role'] = 'accountant'
            elif any(w in all_text for w in ['design', 'photoshop', 'illustrator', 'creative', 'graphic']):
                context['role'] = 'designer'
            elif any(w in all_text for w in ['qa', 'quality assurance', 'test engineer']):
                context['role'] = 'qa engineer'
        
        # Extract level
        if any(w in all_text for w in ['entry level', 'entry-level', 'junior', 'graduate', 'beginner']):
            context['level'] = 'entry'
        elif any(w in all_text for w in ['mid level', 'mid-level', 'intermediate', 'mid']):
            context['level'] = 'mid'
        elif any(w in all_text for w in ['senior', 'lead', 'principal', 'expert']):
            context['level'] = 'senior'
        elif any(w in all_text for w in ['executive', 'director', 'vp', 'head', 'chief']):
            context['level'] = 'executive'
        
        # Check years of experience
        exp_match = re.search(r'(\d+)\+?\s*(?:years|yrs)(?:\s*experience)?', all_text)
        if exp_match and not context['level']:
            years = int(exp_match.group(1))
            if years <= 2: context['level'] = 'entry'
            elif years <= 5: context['level'] = 'mid'
            elif years <= 10: context['level'] = 'senior'
            else: context['level'] = 'executive'
        
        # Extract skills
        found_skills = set()
        for skill in ContextExtractor.TECHNICAL_SKILLS:
            if skill in all_text:
                found_skills.add(skill)
        for skill in ContextExtractor.SOFT_SKILLS:
            if skill in all_text:
                found_skills.add(skill)
        
        # If no skills found, extract from common keywords
        if not found_skills:
            words = all_text.split()
            common_skills = {
                'excel', 'java', 'python', 'sql', 'agile', 'scrum', 'leadership',
                'communication', 'management', 'analysis', 'design', 'testing',
                'programming', 'coding', 'development', '.net', 'c#', 'mvc',
                'photoshop', 'adobe', 'accounts', 'payable', 'receivable',
                'accounting', 'agile', 'qa', 'linux', 'kubernetes', 'wcf',
                'wpf', 'xaml', 'ado.net', 'mvc', 'mvvm', 'jquery'
            }
            for word in words:
                if word in common_skills:
                    found_skills.add(word)
        
        context['skills'] = list(found_skills)[:10]
        
        # Extract test types
        test_types = []
        if any(w in all_text for w in ['technical', 'coding', 'programming', 'knowledge', 'excel', 'office', 'sql', 'java', 'python', '.net', 'c#']):
            test_types.append('K')
        if any(w in all_text for w in ['personality', 'behavioral', 'trait', 'soft skill']):
            test_types.append('P')
        if any(w in all_text for w in ['cognitive', 'aptitude', 'intelligence', 'reasoning']):
            test_types.append('C')
        if any(w in all_text for w in ['situational', 'judgment']):
            test_types.append('S')
        if any(w in all_text for w in ['simulation', 'data entry']):
            test_types.append('K')
        context['test_types'] = test_types if test_types else ['K', 'P', 'C', 'S', 'D']
        
        # Check sufficient info
        context['has_sufficient_info'] = bool(
            (context['skills'] and len(context['skills']) >= 1) or 
            (context['role'] and context['level'])
        )
        
        return context


class Guardrails:
    OFF_TOPIC = [
        r'\b(weather|forecast|temperature)\b', r'\b(news|headlines)\b',
        r'\b(sports|football|basketball|soccer)\b', r'\b(recipe|cooking|food)\b',
        r'\b(movie|film|netflix|actor)\b', r'\b(music|song|artist)\b',
        r'\b(stock|crypto|bitcoin|trading)\b', r'\b(politics|election|vote)\b',
        r'\b(joke|funny|meme|lol)\b',
    ]
    
    HARMFUL = [
        r'\b(hack|crack|exploit)\b', r'\b(illegal|fraud|scam)\b',
        r'\b(violen|kill|murder|weapon)\b',
    ]
    
    @staticmethod
    def is_off_topic(message: str) -> bool:
        msg = message.lower()
        return any(re.search(p, msg) for p in Guardrails.OFF_TOPIC)
    
    @staticmethod
    def is_harmful(message: str) -> bool:
        msg = message.lower()
        return any(re.search(p, msg) for p in Guardrails.HARMFUL)
    
    @staticmethod
    def validate_recommendation(name: str, catalog_names: Set[str]) -> bool:
        return name in catalog_names