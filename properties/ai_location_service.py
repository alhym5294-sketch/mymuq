"""
AI Location Service
Enhanced reverse geocoding and location intelligence for Iraq
"""

import logging
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class LocationData:
    """Location information"""
    latitude: float
    longitude: float
    governorate: Optional[str] = None
    district: Optional[str] = None
    neighborhood: Optional[str] = None
    address: Optional[str] = None
    confidence: float = 0.0
    method: str = "unknown"


class LocationService:
    """Enhanced location service with Iraq-specific intelligence"""
    
    def __init__(self):
        self.geopy_available = self._check_geopy()
        self.iraq_data = self._load_iraq_data()
        logger.info(f"Location service initialized - Geopy: {self.geopy_available}")
    
    def _check_geopy(self) -> bool:
        """Check if geopy is available"""
        try:
            import geopy
            return True
        except ImportError:
            return False
    
    def _load_iraq_data(self) -> Dict:
        """Load Iraq governorates and major cities data"""
        return {
            'governorates': {
                'baghdad': {
                    'name_ar': 'بغداد',
                    'name_en': 'Baghdad',
                    'lat_range': (33.2, 33.4),
                    'lon_range': (44.3, 44.5),
                    'districts': ['الكرخ', 'الرصافة', 'الكاظمية', 'الأعظمية', 'المنصور']
                },
                'basra': {
                    'name_ar': 'البصرة',
                    'name_en': 'Basra',
                    'lat_range': (30.4, 30.6),
                    'lon_range': (47.7, 47.9),
                    'districts': ['أبو الخصيب', 'القرنة', 'الزبير']
                },
                'mosul': {
                    'name_ar': 'الموصل',
                    'name_en': 'Mosul',
                    'lat_range': (36.3, 36.4),
                    'lon_range': (43.0, 43.2),
                    'districts': ['الموصل الجديدة', 'الموصل القديمة']
                },
                'erbil': {
                    'name_ar': 'أربيل',
                    'name_en': 'Erbil',
                    'lat_range': (36.1, 36.3),
                    'lon_range': (43.9, 44.1),
                    'districts': ['المركز', 'شقلاوة', 'كويسنجق']
                },
                'najaf': {
                    'name_ar': 'النجف',
                    'name_en': 'Najaf',
                    'lat_range': (31.9, 32.1),
                    'lon_range': (44.3, 44.4),
                    'districts': ['المركز', 'الكوفة']
                },
                'karbala': {
                    'name_ar': 'كربلاء',
                    'name_en': 'Karbala',
                    'lat_range': (32.5, 32.7),
                    'lon_range': (44.0, 44.1),
                    'districts': ['المركز', 'الهندية']
                },
                'kirkuk': {
                    'name_ar': 'كركوك',
                    'name_en': 'Kirkuk',
                    'lat_range': (35.4, 35.5),
                    'lon_range': (44.3, 44.4),
                    'districts': ['المركز', 'الحويجة']
                },
                'sulaymaniyah': {
                    'name_ar': 'السليمانية',
                    'name_en': 'Sulaymaniyah',
                    'lat_range': (35.5, 35.6),
                    'lon_range': (45.4, 45.5),
                    'districts': ['المركز', 'حلبجة']
                },
                'duhok': {
                    'name_ar': 'دهوك',
                    'name_en': 'Duhok',
                    'lat_range': (36.8, 37.0),
                    'lon_range': (42.9, 43.1),
                    'districts': ['المركز', 'زاخو']
                },
                'anbar': {
                    'name_ar': 'الأنبار',
                    'name_en': 'Anbar',
                    'lat_range': (32.0, 34.0),
                    'lon_range': (41.0, 43.5),
                    'districts': ['الرمادي', 'الفلوجة', 'هيت', 'حديثة']
                },
                'diyala': {
                    'name_ar': 'ديالى',
                    'name_en': 'Diyala',
                    'lat_range': (33.5, 34.5),
                    'lon_range': (44.5, 45.5),
                    'districts': ['بعقوبة', 'خانقين', 'المقدادية']
                },
                'babil': {
                    'name_ar': 'بابل',
                    'name_en': 'Babil',
                    'lat_range': (32.4, 32.6),
                    'lon_range': (44.4, 44.6),
                    'districts': ['الحلة', 'المسيب', 'الهاشمية']
                }
            }
        }
    
    def reverse_geocode(self, latitude: float, longitude: float) -> LocationData:
        """
        Reverse geocode coordinates to location
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            LocationData with location information
        """
        location = LocationData(latitude=latitude, longitude=longitude)
        
        # Try coordinate-based matching first (fast, offline)
        coord_result = self._match_by_coordinates(latitude, longitude)
        if coord_result['confidence'] > 0.5:
            location.governorate = coord_result['governorate']
            location.district = coord_result.get('district')
            location.confidence = coord_result['confidence']
            location.method = "coordinate_matching"
            
            # Try to enhance with geopy if available
            if self.geopy_available:
                geopy_result = self._geocode_with_geopy(latitude, longitude)
                if geopy_result['success']:
                    # Enhance with full address
                    location.address = geopy_result.get('address')
                    location.neighborhood = geopy_result.get('neighborhood')
                    location.confidence = min(location.confidence + 0.2, 1.0)
                    location.method = "hybrid"
            
            return location
        
        # Fallback to geopy only
        if self.geopy_available:
            geopy_result = self._geocode_with_geopy(latitude, longitude)
            if geopy_result['success']:
                location.address = geopy_result.get('address')
                location.governorate = geopy_result.get('governorate')
                location.district = geopy_result.get('district')
                location.neighborhood = geopy_result.get('neighborhood')
                location.confidence = geopy_result.get('confidence', 0.5)
                location.method = "geopy"
                return location
        
        # No method worked
        location.confidence = 0.0
        location.method = "none"
        return location
    
    def _match_by_coordinates(self, lat: float, lon: float) -> Dict:
        """Match coordinates to Iraqi governorates"""
        for gov_key, gov_data in self.iraq_data['governorates'].items():
            lat_range = gov_data['lat_range']
            lon_range = gov_data['lon_range']
            
            if lat_range[0] <= lat <= lat_range[1] and lon_range[0] <= lon <= lon_range[1]:
                # Found matching governorate
                # Calculate distance from center for confidence
                center_lat = (lat_range[0] + lat_range[1]) / 2
                center_lon = (lon_range[0] + lon_range[1]) / 2
                distance = ((lat - center_lat)**2 + (lon - center_lon)**2)**0.5
                
                # Closer to center = higher confidence
                confidence = max(0.5, 1.0 - (distance * 10))
                
                return {
                    'governorate': gov_data['name_ar'],
                    'governorate_en': gov_data['name_en'],
                    'confidence': confidence
                }
        
        # Check if in Iraq at all (rough bounding box)
        if 29.0 <= lat <= 37.5 and 38.5 <= lon <= 48.5:
            return {
                'governorate': None,
                'confidence': 0.3
            }
        
        return {
            'governorate': None,
            'confidence': 0.0
        }
    
    def _geocode_with_geopy(self, lat: float, lon: float) -> Dict:
        """Geocode using geopy/Nominatim"""
        try:
            from geopy.geocoders import Nominatim
            from geopy.exc import GeocoderTimedOut, GeocoderServiceError
            
            geolocator = Nominatim(user_agent="dalal_property_platform", timeout=5)
            
            try:
                location = geolocator.reverse(f"{lat}, {lon}", language='ar')
                
                if not location or not location.address:
                    return {'success': False}
                
                # Parse address
                address = location.address
                address_parts = [part.strip() for part in address.split(',')]
                
                # Extract governorate
                governorate = self._extract_governorate_from_address(address)
                
                # Extract district/neighborhood
                district = address_parts[1] if len(address_parts) > 1 else None
                neighborhood = address_parts[0] if len(address_parts) > 0 else None
                
                return {
                    'success': True,
                    'address': address,
                    'governorate': governorate,
                    'district': district,
                    'neighborhood': neighborhood,
                    'confidence': 0.8
                }
                
            except (GeocoderTimedOut, GeocoderServiceError) as e:
                logger.warning(f"Geopy error: {str(e)}")
                return {'success': False}
                
        except ImportError:
            logger.debug("geopy not available")
            return {'success': False}
        except Exception as e:
            logger.error(f"Geocoding error: {str(e)}")
            return {'success': False}
    
    def _extract_governorate_from_address(self, address: str) -> Optional[str]:
        """Extract Iraqi governorate from address string"""
        # List of governorates in both Arabic and English
        governorates = [
            ('بغداد', 'Baghdad'),
            ('البصرة', 'Basra'),
            ('الموصل', 'Mosul'),
            ('نينوى', 'Nineveh'),
            ('أربيل', 'Erbil'),
            ('دهوك', 'Duhok'),
            ('السليمانية', 'Sulaymaniyah'),
            ('كربلاء', 'Karbala'),
            ('النجف', 'Najaf'),
            ('القادسية', 'Qadisiyyah'),
            ('ديالى', 'Diyala'),
            ('الأنبار', 'Anbar'),
            ('بابل', 'Babil'),
            ('صلاح الدين', 'Saladin'),
            ('واسط', 'Wasit'),
            ('ميسان', 'Maysan'),
            ('المثنى', 'Muthanna'),
            ('ذي قار', 'Dhi Qar'),
            ('كركوك', 'Kirkuk')
        ]
        
        address_lower = address.lower()
        
        for arabic, english in governorates:
            if arabic in address or english.lower() in address_lower:
                return arabic
        
        return None
    
    def geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Forward geocode: convert address to coordinates
        
        Args:
            address: Address string
            
        Returns:
            Tuple of (latitude, longitude) or None
        """
        if not self.geopy_available:
            logger.warning("geopy not available for forward geocoding")
            return None
        
        try:
            from geopy.geocoders import Nominatim
            from geopy.exc import GeocoderTimedOut
            
            geolocator = Nominatim(user_agent="dalal_property_platform", timeout=5)
            
            # Add Iraq context to address
            full_address = f"{address}, Iraq"
            
            try:
                location = geolocator.geocode(full_address)
                if location:
                    return (location.latitude, location.longitude)
            except GeocoderTimedOut:
                logger.warning("Geocoding timeout")
            
            return None
            
        except Exception as e:
            logger.error(f"Forward geocoding error: {str(e)}")
            return None
    
    def get_nearby_poi(self, lat: float, lon: float, radius_km: float = 2.0) -> List[str]:
        """
        Get points of interest near location
        
        Args:
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of nearby POI categories
        """
        # This would integrate with a POI database or service
        # For now, return based on governorate
        location = self.reverse_geocode(lat, lon)
        
        if not location.governorate:
            return []
        
        # Common POIs by governorate
        poi_map = {
            'بغداد': ['مطار بغداد الدولي', 'الجامعات', 'المراكز التجارية', 'المستشفيات'],
            'البصرة': ['ميناء أم قصر', 'شط العرب', 'المراكز التجارية'],
            'أربيل': ['مطار أربيل الدولي', 'القلعة', 'المراكز التجارية'],
            'النجف': ['الحرم العلوي', 'المطار', 'الفنادق'],
            'كربلاء': ['الحرم الحسيني', 'الحرم العباسي', 'الفنادق']
        }
        
        return poi_map.get(location.governorate, [])


# Global instance
location_service = LocationService()
