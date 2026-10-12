"""
AI Image Intelligence Service
Enhanced image analysis with PIL-based computer vision
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ImageCategory(Enum):
    """Categories for property images"""
    EXTERIOR = "exterior"
    INTERIOR = "interior"
    ROOM = "room"
    KITCHEN = "kitchen"
    BATHROOM = "bathroom"
    GARDEN = "garden"
    ROOF = "roof"
    GARAGE = "garage"
    OFFICE = "office"
    SHOP = "shop"
    LAND = "land"
    LIVING_ROOM = "living_room"
    BEDROOM = "bedroom"
    UNCLASSIFIED = "unclassified"


@dataclass
class ImageAnalysisResult:
    """Result from image analysis"""
    category: ImageCategory
    confidence: float
    quality_score: float
    properties: Dict
    visible_elements: List[str]
    suggestions: List[str]


class ImageIntelligenceService:
    """
    Enhanced image analysis service with PIL-based computer vision
    Analyzes property images for category, quality, and visible elements
    """
    
    def __init__(self):
        self.pil_available = self._check_pil()
        logger.info(f"Image intelligence initialized - PIL: {self.pil_available}")
    
    def _check_pil(self) -> bool:
        """Check if PIL/Pillow is available"""
        try:
            from PIL import Image
            return True
        except ImportError:
            return False
    
    def analyze_image(self, 
                     image_data: bytes,
                     filename: str = None,
                     related_property_type: str = None) -> ImageAnalysisResult:
        """
        Analyze image comprehensively
        
        Args:
            image_data: Raw image bytes
            filename: Original filename for hints
            related_property_type: Property type for context
            
        Returns:
            ImageAnalysisResult with analysis
        """
        filename = filename or ""
        filename_lower = filename.lower()
        
        # Initialize results
        category = ImageCategory.UNCLASSIFIED
        confidence = 0.0
        properties = {}
        visible_elements = []
        suggestions = []
        
        # Try PIL-based analysis
        if self.pil_available:
            pil_analysis = self._analyze_with_pil(image_data, filename_lower)
            properties.update(pil_analysis['properties'])
            
            # Use PIL analysis for category if confident
            if pil_analysis['confidence'] > confidence:
                category = pil_analysis['category']
                confidence = pil_analysis['confidence']
                visible_elements = pil_analysis['visible_elements']
        
        # Filename-based analysis (always run as backup/enhancement)
        filename_analysis = self._analyze_filename(filename_lower)
        if filename_analysis['confidence'] > confidence:
            category = filename_analysis['category']
            confidence = filename_analysis['confidence']
        
        # Property type context
        if related_property_type and confidence < 0.7:
            context_analysis = self._analyze_with_context(
                filename_lower, 
                properties, 
                related_property_type
            )
            if context_analysis['confidence'] > confidence:
                category = context_analysis['category']
                confidence = context_analysis['confidence']
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(properties, len(image_data))
        
        # Generate suggestions
        suggestions = self._generate_suggestions(category, quality_score, properties)
        
        return ImageAnalysisResult(
            category=category,
            confidence=confidence,
            quality_score=quality_score,
            properties=properties,
            visible_elements=visible_elements,
            suggestions=suggestions
        )
    
    def _analyze_with_pil(self, image_data: bytes, filename_lower: str) -> Dict:
        """Analyze image using PIL"""
        try:
            from PIL import Image
            import io
            
            # Load image
            img = Image.open(io.BytesIO(image_data))
            
            # Extract properties
            properties = {
                'width': img.width,
                'height': img.height,
                'mode': img.mode,
                'format': img.format,
                'aspect_ratio': img.width / img.height if img.height > 0 else 1.0
            }
            
            is_landscape = properties['aspect_ratio'] > 1.2
            is_portrait = properties['aspect_ratio'] < 0.8
            
            # Analyze colors if RGB
            if img.mode in ('RGB', 'RGBA'):
                color_analysis = self._analyze_colors(img)
                properties.update(color_analysis)
            
            # Determine category based on properties
            category = ImageCategory.UNCLASSIFIED
            confidence = 0.0
            visible_elements = []
            
            # Landscape + bright often means exterior
            if is_landscape and properties.get('brightness', 0.5) > 0.6:
                category = ImageCategory.EXTERIOR
                confidence = 0.5
                visible_elements.append('outdoor scene')
            
            # Portrait/square + indoor brightness often means interior
            elif not is_landscape and properties.get('brightness', 0.5) < 0.6:
                category = ImageCategory.INTERIOR
                confidence = 0.4
                visible_elements.append('indoor scene')
            
            # Add filename hints to elements
            element_keywords = {
                'window': ['window', 'نافذة'],
                'door': ['door', 'باب'],
                'pool': ['pool', 'مسبح'],
                'balcony': ['balcony', 'شرفة'],
                'furniture': ['furniture', 'أثاث']
            }
            
            for element, keywords in element_keywords.items():
                if any(kw in filename_lower for kw in keywords):
                    visible_elements.append(element)
            
            return {
                'category': category,
                'confidence': confidence,
                'properties': properties,
                'visible_elements': visible_elements
            }
            
        except Exception as e:
            logger.error(f"PIL analysis error: {str(e)}")
            return {
                'category': ImageCategory.UNCLASSIFIED,
                'confidence': 0.0,
                'properties': {'error': str(e)},
                'visible_elements': []
            }
    
    def _analyze_colors(self, img) -> Dict:
        """Analyze color properties of image"""
        try:
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize for speed
            img_small = img.resize((100, 100))
            pixels = list(img_small.getdata())
            
            # Calculate average brightness
            brightness_values = [sum(pixel[:3]) / 3 for pixel in pixels]
            avg_brightness = sum(brightness_values) / len(brightness_values)
            
            # Calculate color variance (how colorful vs grayscale)
            color_variance = sum(
                max(pixel) - min(pixel) for pixel in pixels
            ) / len(pixels)
            
            return {
                'brightness': avg_brightness / 255,
                'color_variance': color_variance / 255,
                'is_grayscale': color_variance < 30
            }
            
        except Exception as e:
            logger.error(f"Color analysis error: {str(e)}")
            return {}
    
    def _analyze_filename(self, filename_lower: str) -> Dict:
        """Analyze filename for category hints"""
        category_keywords = {
            ImageCategory.EXTERIOR: ['exterior', 'outside', 'front', 'facade', 'building', 'واجهة', 'خارجي'],
            ImageCategory.INTERIOR: ['interior', 'inside', 'داخلي'],
            ImageCategory.KITCHEN: ['kitchen', 'مطبخ'],
            ImageCategory.BATHROOM: ['bathroom', 'bath', 'wc', 'حمام'],
            ImageCategory.BEDROOM: ['bedroom', 'bed', 'غرفة نوم', 'نوم'],
            ImageCategory.LIVING_ROOM: ['living', 'lounge', 'hall', 'صالة', 'غرفة جلوس'],
            ImageCategory.GARDEN: ['garden', 'yard', 'حديقة'],
            ImageCategory.GARAGE: ['garage', 'parking', 'كراج'],
            ImageCategory.OFFICE: ['office', 'مكتب'],
            ImageCategory.SHOP: ['shop', 'store', 'محل', 'متجر'],
            ImageCategory.LAND: ['land', 'plot', 'أرض', 'قطعة']
        }
        
        for category, keywords in category_keywords.items():
            for keyword in keywords:
                if keyword in filename_lower:
                    return {
                        'category': category,
                        'confidence': 0.75
                    }
        
        return {
            'category': ImageCategory.UNCLASSIFIED,
            'confidence': 0.0
        }
    
    def _analyze_with_context(self, filename_lower: str, properties: Dict, property_type: str) -> Dict:
        """Use property type for context"""
        property_type_lower = property_type.lower()
        
        # Land/plot properties
        if any(word in property_type_lower for word in ['land', 'أرض', 'plot']):
            return {
                'category': ImageCategory.LAND,
                'confidence': 0.6
            }
        
        # Office properties
        if any(word in property_type_lower for word in ['office', 'مكتب']):
            return {
                'category': ImageCategory.OFFICE,
                'confidence': 0.5
            }
        
        # Shop/commercial
        if any(word in property_type_lower for word in ['shop', 'store', 'محل', 'تجاري']):
            return {
                'category': ImageCategory.SHOP,
                'confidence': 0.5
            }
        
        return {
            'category': ImageCategory.UNCLASSIFIED,
            'confidence': 0.0
        }
    
    def _calculate_quality_score(self, properties: Dict, file_size: int) -> float:
        """Calculate image quality score"""
        score = 0.5
        
        # File size consideration
        if file_size > 500000:  # >500KB
            score = 0.8
        elif file_size > 100000:  # >100KB
            score = 0.7
        elif file_size < 10000:  # <10KB
            score = 0.3
        
        # Resolution consideration
        if 'width' in properties and 'height' in properties:
            pixels = properties['width'] * properties['height']
            if pixels > 2000000:  # >2MP
                score = min(score + 0.1, 0.95)
            elif pixels < 300000:  # <0.3MP
                score = max(score - 0.2, 0.1)
        
        # Brightness consideration
        if 'brightness' in properties:
            brightness = properties['brightness']
            # Penalize very dark or very bright images
            if 0.2 < brightness < 0.8:
                score = min(score + 0.05, 0.95)
            else:
                score = max(score - 0.1, 0.1)
        
        return score
    
    def _generate_suggestions(self, category: ImageCategory, quality_score: float, properties: Dict) -> List[str]:
        """Generate suggestions for image improvement"""
        suggestions = []
        
        # Quality suggestions
        if quality_score < 0.5:
            suggestions.append("يُفضل رفع صورة بجودة أعلى")
        
        if 'width' in properties and properties['width'] < 800:
            suggestions.append("يُفضل رفع صورة بدقة أعلى (800px على الأقل)")
        
        if 'brightness' in properties:
            if properties['brightness'] < 0.3:
                suggestions.append("الصورة مظلمة، يُفضل التقاط صور بإضاءة أفضل")
            elif properties['brightness'] > 0.85:
                suggestions.append("الصورة ساطعة جداً، تحقق من الإضاءة")
        
        # Category suggestions
        if category == ImageCategory.UNCLASSIFIED:
            suggestions.append("لم نتمكن من تصنيف الصورة، يُفضل إعادة تسمية الملف بوصف واضح")
        
        return suggestions


# Global instance
image_intelligence_service = ImageIntelligenceService()
