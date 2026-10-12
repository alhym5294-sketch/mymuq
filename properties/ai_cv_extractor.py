"""
AI CV Extractor Service
Enhanced CV parsing and information extraction with pattern matching
"""

import logging
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class CVData:
    """Structured CV data"""
    # Personal Info
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    
    # Professional
    skills: List[str] = field(default_factory=list)
    experience: List[Dict] = field(default_factory=list)
    education: List[Dict] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    
    # Metadata
    total_years_experience: float = 0.0
    confidence: float = 0.0
    extraction_method: str = "pattern_matching"


class CVExtractorService:
    """Enhanced CV extraction with intelligent pattern matching"""
    
    def __init__(self):
        self.tech_skills = self._load_tech_skills()
        self.soft_skills = self._load_soft_skills()
        self.languages_list = self._load_languages()
    
    def _load_tech_skills(self) -> List[str]:
        """Load common tech skills"""
        return [
            # Programming
            'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
            'kotlin', 'swift', 'scala', 'r', 'matlab', 'perl',
            # Web
            'html', 'css', 'react', 'angular', 'vue', 'nodejs', 'express', 'django', 'flask',
            'spring', 'asp.net', 'laravel', 'wordpress', 'jquery',
            # Database
            'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'cassandra', 'oracle', 'sqlserver',
            'dynamodb', 'elasticsearch',
            # Cloud
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible',
            # Mobile
            'android', 'ios', 'flutter', 'react native', 'xamarin',
            # Data Science
            'machine learning', 'deep learning', 'tensorflow', 'pytorch', 'scikit-learn',
            'pandas', 'numpy', 'data analysis', 'statistics',
            # Tools
            'git', 'jenkins', 'gitlab', 'jira', 'agile', 'scrum', 'ci/cd'
        ]
    
    def _load_soft_skills(self) -> List[str]:
        """Load common soft skills"""
        return [
            'leadership', 'communication', 'teamwork', 'problem solving',
            'project management', 'time management', 'critical thinking',
            'القيادة', 'التواصل', 'العمل الجماعي', 'حل المشكلات', 'إدارة المشاريع'
        ]
    
    def _load_languages(self) -> List[str]:
        """Load common languages"""
        return [
            'arabic', 'العربية', 'english', 'الإنجليزية', 'french', 'الفرنسية',
            'german', 'الألمانية', 'spanish', 'الإسبانية', 'turkish', 'التركية',
            'kurdish', 'الكردية'
        ]
    
    def extract_cv_data(self, cv_text: str) -> CVData:
        """Extract structured data from CV text"""
        cv_data = CVData()
        
        # Clean text
        text = self._clean_text(cv_text)
        
        # Extract personal info
        cv_data.name = self._extract_name(text)
        cv_data.email = self._extract_email(text)
        cv_data.phone = self._extract_phone(text)
        cv_data.location = self._extract_location(text)
        
        # Extract skills
        cv_data.skills = self._extract_skills(text)
        
        # Extract experience
        cv_data.experience = self._extract_experience(text)
        cv_data.total_years_experience = self._calculate_total_experience(cv_data.experience)
        
        # Extract education
        cv_data.education = self._extract_education(text)
        
        # Extract languages
        cv_data.languages = self._extract_languages(text)
        
        # Extract certifications
        cv_data.certifications = self._extract_certifications(text)
        
        # Calculate confidence
        cv_data.confidence = self._calculate_confidence(cv_data)
        
        return cv_data
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep Arabic, English, numbers, basic punctuation
        text = re.sub(r'[^\w\s\u0600-\u06FF@.+\-,;:]', '', text)
        return text.strip()
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name using multiple patterns"""
        patterns = [
            # English name patterns
            r'(?:name|full name)\s*[:\-]?\s*([A-Z][a-z]+ [A-Z][a-z]+(?:\s[A-Z][a-z]+)?)',
            r'^([A-Z][a-z]+ [A-Z][a-z]+(?:\s[A-Z][a-z]+)?)',
            # Arabic name patterns
            r'(?:الاسم|الاسم الكامل)\s*[:\-]?\s*([\u0600-\u06FF\s]+)',
            r'^([\u0600-\u06FF]{3,}(?:\s[\u0600-\u06FF]{3,})+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                if len(name.split()) >= 2:  # At least first and last name
                    return name
        
        return None
    
    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address"""
        pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        matches = re.findall(pattern, text)
        return matches[0] if matches else None
    
    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number"""
        patterns = [
            r'\b\+?\d{10,15}\b',  # International or local
            r'\b0\d{9,10}\b',  # Local format
            r'\(\d{3}\)\s?\d{3}-?\d{4}'  # (XXX) XXX-XXXX
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            if matches:
                return matches[0]
        
        return None
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location"""
        # Iraqi cities
        iraqi_cities = ['baghdad', 'basra', 'mosul', 'erbil', 'najaf', 'karbala', 'kirkuk', 
                       'بغداد', 'البصرة', 'الموصل', 'أربيل', 'النجف', 'كربلاء', 'كركوك']
        
        text_lower = text.lower()
        for city in iraqi_cities:
            if city in text_lower:
                return city.title()
        
        return None
    
    def _extract_skills(self, text: str) -> List[str]:
        """Extract technical and soft skills"""
        text_lower = text.lower()
        found_skills = []
        
        # Check tech skills
        for skill in self.tech_skills:
            if skill.lower() in text_lower:
                found_skills.append(skill)
        
        # Check soft skills
        for skill in self.soft_skills:
            if skill.lower() in text_lower:
                found_skills.append(skill)
        
        # Remove duplicates and return
        return list(set(found_skills))
    
    def _extract_experience(self, text: str) -> List[Dict]:
        """Extract work experience"""
        experiences = []
        
        # Pattern for experience sections
        exp_patterns = [
            r'(?:experience|work experience|employment history|الخبرة العملية)',
            r'(?:position|role|job title)',
            r'(?:company|organization|employer|الشركة)'
        ]
        
        # Look for job titles
        job_titles = [
            'developer', 'engineer', 'manager', 'analyst', 'consultant', 'designer',
            'architect', 'lead', 'senior', 'junior', 'intern',
            'مطور', 'مهندس', 'مدير', 'محلل', 'مستشار', 'مصمم'
        ]
        
        text_lower = text.lower()
        for title in job_titles:
            if title in text_lower:
                # Find context around title
                pattern = rf'(.{{0,50}}{title}.{{0,100}})'
                matches = re.findall(pattern, text_lower, re.IGNORECASE)
                
                for match in matches:
                    exp = {
                        'title': title,
                        'company': 'Unknown',
                        'duration': self._extract_duration(match),
                        'description': match[:100]
                    }
                    experiences.append(exp)
                    break  # Just take first occurrence of each title
        
        return experiences
    
    def _extract_duration(self, text: str) -> Optional[str]:
        """Extract duration from text"""
        # Pattern for years
        year_pattern = r'(20\d{2}|19\d{2})'
        years = re.findall(year_pattern, text)
        
        if len(years) >= 2:
            return f"{years[0]} - {years[1]}"
        elif len(years) == 1:
            return f"{years[0]} - Present"
        
        return None
    
    def _calculate_total_experience(self, experiences: List[Dict]) -> float:
        """Calculate total years of experience"""
        total = 0.0
        
        for exp in experiences:
            duration = exp.get('duration', '')
            if duration and '-' in duration:
                parts = duration.split('-')
                try:
                    start_year = int(re.search(r'\d{4}', parts[0]).group())
                    if 'present' in parts[1].lower():
                        end_year = datetime.now().year
                    else:
                        end_year = int(re.search(r'\d{4}', parts[1]).group())
                    
                    years = end_year - start_year
                    total += max(years, 0)
                except:
                    total += 1.0  # Default 1 year if parsing fails
        
        return total
    
    def _extract_education(self, text: str) -> List[Dict]:
        """Extract education"""
        education_list = []
        
        # Degrees
        degrees = {
            'phd': ['phd', 'ph.d', 'doctorate', 'دكتوراه'],
            'master': ['master', 'msc', 'm.sc', 'ماجستير'],
            'bachelor': ['bachelor', 'bsc', 'b.sc', 'بكالوريوس'],
            'diploma': ['diploma', 'دبلوم']
        }
        
        text_lower = text.lower()
        
        for degree_type, keywords in degrees.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # Find context
                    pattern = rf'(.{{0,30}}{keyword}.{{0,70}})'
                    matches = re.findall(pattern, text_lower, re.IGNORECASE)
                    
                    if matches:
                        edu = {
                            'degree': degree_type.upper(),
                            'field': self._extract_field_of_study(matches[0]),
                            'institution': 'Unknown',
                            'year': self._extract_year(matches[0])
                        }
                        education_list.append(edu)
                        break
        
        return education_list
    
    def _extract_field_of_study(self, text: str) -> str:
        """Extract field of study"""
        fields = [
            'computer science', 'engineering', 'business', 'medicine', 'law',
            'علوم الحاسوب', 'هندسة', 'إدارة أعمال', 'طب', 'قانون'
        ]
        
        text_lower = text.lower()
        for field in fields:
            if field in text_lower:
                return field
        
        return 'Unknown'
    
    def _extract_year(self, text: str) -> Optional[int]:
        """Extract year from text"""
        pattern = r'(20\d{2}|19\d{2})'
        years = re.findall(pattern, text)
        return int(years[0]) if years else None
    
    def _extract_languages(self, text: str) -> List[str]:
        """Extract languages"""
        found_langs = []
        text_lower = text.lower()
        
        for lang in self.languages_list:
            if lang in text_lower:
                # Normalize name
                if lang in ['arabic', 'العربية']:
                    found_langs.append('Arabic')
                elif lang in ['english', 'الإنجليزية']:
                    found_langs.append('English')
                else:
                    found_langs.append(lang.title())
        
        return list(set(found_langs))
    
    def _extract_certifications(self, text: str) -> List[str]:
        """Extract certifications"""
        certs = []
        
        # Common certifications
        cert_keywords = [
            'pmp', 'aws', 'azure', 'google cloud', 'cissp', 'cisa', 'cism',
            'certified', 'certificate', 'certification', 'شهادة'
        ]
        
        text_lower = text.lower()
        for keyword in cert_keywords:
            if keyword in text_lower:
                # Find context
                pattern = rf'(.{{0,20}}{keyword}.{{0,40}})'
                matches = re.findall(pattern, text_lower, re.IGNORECASE)
                if matches:
                    certs.append(matches[0].strip()[:50])
        
        return certs
    
    def _calculate_confidence(self, cv_data: CVData) -> float:
        """Calculate extraction confidence"""
        score = 0.0
        
        if cv_data.name:
            score += 0.15
        if cv_data.email:
            score += 0.10
        if cv_data.phone:
            score += 0.10
        if cv_data.skills:
            score += 0.25
        if cv_data.experience:
            score += 0.25
        if cv_data.education:
            score += 0.15
        
        return min(score, 1.0)


# Global instance
cv_extractor_service = CVExtractorService()
