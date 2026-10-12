"""
Map API Endpoints for Interactive Maps
Provides APIs for heatmaps, area statistics, nearby amenities, and location-based search
"""

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Min, Max, Count, Q, F
from django.core.cache import cache
import logging
import math

from .models import Property, AreaStats, Amenity, HeatmapData
from .constants import PUBLIC_LISTING_STATUSES
from .permissions_centralized import rate_limit, get_client_ip

logger = logging.getLogger(__name__)

# Iraq plus a margin, and the globe as the hard ceiling for outside-Iraq listings.
IRAQ_LAT_RANGE = (29.0, 38.0)
IRAQ_LNG_RANGE = (38.0, 49.0)

MAX_RADIUS_KM = 100
MAX_MAP_LIMIT = 200


def get_cache_key(*args):
    """Generate a cache key from arguments"""
    return "map_" + "_".join(str(arg) for arg in args)


def public_properties():
    """Base queryset of listings that may appear on a public map."""
    return Property.objects.filter(
        status__in=PUBLIC_LISTING_STATUSES
    ).exclude(is_frozen=True).exclude(
        latitude__isnull=True
    ).exclude(longitude__isnull=True).exclude(
        latitude=0, longitude=0
    )


def parse_coordinate(value, name, kind):
    """Return (float, None) for a usable coordinate, else (None, error message).

    kind is 'lat' or 'lng'. Iraq-only enforcement lives in
    gps_utils.LocationValidator; outside-Iraq listings are legitimate here, so the
    only gate is the geographic range of the planet.
    """
    low, high = (-90.0, 90.0) if kind == 'lat' else (-180.0, 180.0)
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, f'Invalid value for {name}'
    if not low <= number <= high:
        return None, f'{name} must be between {low} and {high}'
    return number, None


def parse_positive_number(value, name, default, maximum):
    """Clamp a numeric request parameter into (0, maximum]; reject non-numeric input.

    maximum=None means the value has no upper bound.
    """
    if value in (None, ''):
        return default, None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, f'Invalid value for {name}'
    if number <= 0:
        return None, f'{name} must be greater than zero'
    if maximum is not None:
        number = min(number, maximum)
    return number, None


def parse_int(value, name, default, maximum):
    """Clamp an integer parameter into [0, maximum]; maximum=None means unbounded."""
    if value in (None, ''):
        return default, None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None, f'Invalid value for {name}'
    if number < 0:
        return None, f'{name} must not be negative'
    if maximum is not None:
        number = min(number, maximum)
    return number, None


def bounding_box(lat, lng, radius_km):
    """SQL-filterable bbox so distance work never scans the whole table."""
    lat_delta = radius_km / 111.0
    cos_lat = math.cos(math.radians(lat))
    # Flatten the pole singularity: a listing near lat 90 gets the full longitude range.
    lng_delta = radius_km / 111.0 / max(cos_lat, 0.01)
    return (
        max(lat - lat_delta, -90.0), min(lat + lat_delta, 90.0),
        max(lng - lng_delta, -180.0), min(lng + lng_delta, 180.0),
    )


def bad_request(message):
    return JsonResponse({'error': message}, status=400)


@rate_limit(max_requests=50, period=60)
@require_GET
def price_heatmap_api(request):
    """
    API: Get price heatmap data for a specific area
    Returns heatmap grid cells with price density values
    """
    governorate = request.GET.get('governorate')
    city = request.GET.get('city')
    property_type = request.GET.get('property_type', '')
    grid_size, grid_error = parse_positive_number(
        request.GET.get('grid_size', 0.01), 'grid_size', 0.01, 1.0
    )
    if grid_error:
        return JsonResponse({'error': grid_error}, status=400)
    
    if not governorate or not city:
        user_info = request.user.username if request.user.is_authenticated else 'anonymous'
        logger.warning(f'Missing parameters in heatmap API by user {user_info}')
        return JsonResponse({
            'error': 'Missing required parameters: governorate and city'
        }, status=400)
    
    # Check cache
    cache_key = get_cache_key('heatmap', governorate, city, property_type, grid_size)
    cached_data = cache.get(cache_key)
    if cached_data:
        return JsonResponse(cached_data)
    
    try:
        # Generate heatmap data
        heatmap_data = HeatmapData.generate_heatmap(
            governorate=governorate,
            city=city,
            property_type=property_type if property_type else None,
            grid_size=grid_size
        )
        
        # Format response
        response_data = {
            'governorate': governorate,
            'city': city,
            'property_type': property_type,
            'grid_size': grid_size,
            'data': [
                {
                    'lat_min': float(cell.lat_min),
                    'lat_max': float(cell.lat_max),
                    'lng_min': float(cell.lng_min),
                    'lng_max': float(cell.lng_max),
                    'value': float(cell.value),
                    'property_count': cell.property_count
                }
                for cell in heatmap_data
            ],
            'total_cells': len(heatmap_data)
        }
        
        # Cache for 1 hour
        cache.set(cache_key, response_data, 3600)
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error generating heatmap: {str(e)}")
        return JsonResponse({
            'error': 'Failed to generate heatmap data'
        }, status=500)


@rate_limit(max_requests=50, period=60)
@require_GET
def area_stats_api(request):
    """
    API: Get area statistics (average prices, property counts, trends)
    Returns statistical data for different areas
    """
    governorate = request.GET.get('governorate')
    city = request.GET.get('city')
    district = request.GET.get('district', '')
    area = request.GET.get('area', '')
    
    # Build query
    stats_query = AreaStats.objects.all()
    if governorate:
        stats_query = stats_query.filter(governorate=governorate)
    if city:
        stats_query = stats_query.filter(city=city)
    if district:
        stats_query = stats_query.filter(district=district)
    if area:
        stats_query = stats_query.filter(area=area)
    
    try:
        stats = stats_query.order_by('-updated_at')[:100]
        
        response_data = {
            'areas': [
                {
                    'governorate': stat.governorate,
                    'city': stat.city,
                    'district': stat.district,
                    'area': stat.area,
                    'avg_price': float(stat.avg_price) if stat.avg_price else None,
                    'avg_price_per_sqm': float(stat.avg_price_per_sqm) if stat.avg_price_per_sqm else None,
                    'min_price': float(stat.min_price) if stat.min_price else None,
                    'max_price': float(stat.max_price) if stat.max_price else None,
                    'total_properties': stat.total_properties,
                    'sale_properties': stat.sale_properties,
                    'rent_properties': stat.rent_properties,
                    'price_trend': stat.price_trend,
                    'price_change_percent': float(stat.price_change_percent) if stat.price_change_percent else None,
                    'view_count': stat.view_count,
                    'favorite_count': stat.favorite_count,
                    'bounds': {
                        'south': float(stat.bounds_south) if stat.bounds_south else None,
                        'north': float(stat.bounds_north) if stat.bounds_north else None,
                        'west': float(stat.bounds_west) if stat.bounds_west else None,
                        'east': float(stat.bounds_east) if stat.bounds_east else None,
                    } if stat.bounds_south else None
                }
                for stat in stats
            ],
            'total': len(stats)
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error fetching area stats: {str(e)}")
        return JsonResponse({
            'error': 'Failed to fetch area statistics'
        }, status=500)


@rate_limit(max_requests=50, period=60)
@require_GET
def average_price_by_area_api(request):
    """
    API: Get average property prices by area
    Returns average prices grouped by city/district/area
    """
    governorate = request.GET.get('governorate')
    property_type = request.GET.get('property_type', '')
    purpose = request.GET.get('transaction_type', '')
    
    # Build property query
    property_query = public_properties()
    
    if governorate:
        property_query = property_query.filter(governorate=governorate)
    if property_type:
        property_query = property_query.filter(type=property_type)
    if purpose:
        property_query = property_query.filter(purpose=purpose)
    
    try:
        # Group by city and calculate averages
        city_stats = property_query.values('city').annotate(
            avg_price=Avg('price'),
            min_price=Min('price'),
            max_price=Max('price'),
            property_count=Count('id')
        ).order_by('-avg_price')
        
        # Group by district for more detail
        district_stats = property_query.values('city', 'district').annotate(
            avg_price=Avg('price'),
            min_price=Min('price'),
            max_price=Max('price'),
            property_count=Count('id')
        ).order_by('-avg_price')
        
        response_data = {
            'by_city': [
                {
                    'city': stat['city'],
                    'avg_price': float(stat['avg_price']) if stat['avg_price'] else None,
                    'min_price': float(stat['min_price']) if stat['min_price'] else None,
                    'max_price': float(stat['max_price']) if stat['max_price'] else None,
                    'property_count': stat['property_count']
                }
                for stat in city_stats
            ],
            'by_district': [
                {
                    'city': stat['city'],
                    'district': stat['district'],
                    'avg_price': float(stat['avg_price']) if stat['avg_price'] else None,
                    'min_price': float(stat['min_price']) if stat['min_price'] else None,
                    'max_price': float(stat['max_price']) if stat['max_price'] else None,
                    'property_count': stat['property_count']
                }
                for stat in district_stats
            ]
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error calculating average prices: {str(e)}")
        return JsonResponse({
            'error': 'Failed to calculate average prices'
        }, status=500)


@rate_limit(max_requests=50, period=60)
@require_GET
def nearby_amenities_api(request):
    """
    API: Get nearby amenities (schools, hospitals, markets, etc.)
    Returns amenities within a specified radius of a location
    """
    latitude = request.GET.get('latitude')
    longitude = request.GET.get('longitude')
    amenity_types = request.GET.get('types', '').split(',') if request.GET.get('types') else []

    lat, lat_error = parse_coordinate(latitude, 'latitude', 'lat')
    if lat_error:
        return JsonResponse({'error': lat_error}, status=400)
    lng, lng_error = parse_coordinate(longitude, 'longitude', 'lng')
    if lng_error:
        return JsonResponse({'error': lng_error}, status=400)
    radius_km, radius_error = parse_positive_number(
        request.GET.get('radius', 2.0), 'radius', 2.0, MAX_RADIUS_KM
    )
    if radius_error:
        return JsonResponse({'error': radius_error}, status=400)

    try:
        # Narrow with a SQL bbox first, then measure exactly; Amenity.objects.all()
        # would run a Haversine in Python over every row in the table.
        min_lat, max_lat, min_lng, max_lng = bounding_box(lat, lng, radius_km)
        amenities_query = Amenity.objects.filter(
            latitude__gte=min_lat,
            latitude__lte=max_lat,
            longitude__gte=min_lng,
            longitude__lte=max_lng,
        )
        
        if amenity_types:
            amenities_query = amenities_query.filter(amenity_type__in=amenity_types)
        
        # Filter by distance using Haversine formula
        nearby_amenities = []
        for amenity in amenities_query:
            distance = amenity.calculate_distance_to_property(lat, lng)
            if distance <= radius_km:
                nearby_amenities.append({
                    'id': amenity.id,
                    'name': amenity.name,
                    'type': amenity.amenity_type,
                    'type_display': amenity.get_amenity_type_display(),
                    'latitude': float(amenity.latitude),
                    'longitude': float(amenity.longitude),
                    'distance_km': round(distance, 2),
                    'address': amenity.address,
                    'phone': amenity.phone,
                    'website': amenity.website,
                    'rating': float(amenity.rating) if amenity.rating else None,
                    'opening_hours': amenity.opening_hours,
                    # Additional fields based on type
                    'education_level': amenity.education_level if amenity.amenity_type in ['school', 'university'] else None,
                    'student_count': amenity.student_count if amenity.amenity_type in ['school', 'university'] else None,
                    'bed_count': amenity.bed_count if amenity.amenity_type == 'hospital' else None,
                    'emergency_services': amenity.emergency_services if amenity.amenity_type == 'hospital' else None,
                })
        
        # Sort by distance
        nearby_amenities.sort(key=lambda x: x['distance_km'])
        
        # Group by type
        grouped_amenities = {}
        for amenity in nearby_amenities:
            amenity_type = amenity['type_display']
            if amenity_type not in grouped_amenities:
                grouped_amenities[amenity_type] = []
            grouped_amenities[amenity_type].append(amenity)
        
        response_data = {
            'latitude': lat,
            'longitude': lng,
            'radius_km': radius_km,
            'total_count': len(nearby_amenities),
            'amenities': nearby_amenities,
            'grouped_by_type': grouped_amenities
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error fetching nearby amenities: {str(e)}")
        return JsonResponse({
            'error': 'Failed to fetch nearby amenities'
        }, status=500)


@rate_limit(max_requests=50, period=60)
@require_GET
def distance_calculation_api(request):
    """
    API: Calculate distance and estimated travel time between two locations
    Returns distance in km and estimated travel time by car
    """
    from_lat = request.GET.get('from_latitude')
    from_lng = request.GET.get('from_longitude')
    to_lat = request.GET.get('to_latitude')
    to_lng = request.GET.get('to_longitude')
    transport_mode = request.GET.get('transport_mode', 'car')  # car, walking, cycling

    for raw, name, kind in (
        (from_lat, 'from_latitude', 'lat'), (from_lng, 'from_longitude', 'lng'),
        (to_lat, 'to_latitude', 'lat'), (to_lng, 'to_longitude', 'lng'),
    ):
        value, error = parse_coordinate(raw, name, kind)
        if error:
            return JsonResponse({'error': error}, status=400)

    try:
        # Calculate distance using Haversine formula
        lat1, lng1 = math.radians(float(from_lat)), math.radians(float(from_lng))
        lat2, lng2 = math.radians(float(to_lat)), math.radians(float(to_lng))
        
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Earth's radius in km
        distance_km = 6371 * c
        
        # Straight-line distance is not a road route, so this is explicitly a
        # rough estimate; road distance comes from map_api_directions (OSRM).
        transport_speeds = {
            'car': 40,      # Average speed in km/h for urban areas
            'walking': 5,   # Average walking speed in km/h
            'cycling': 15   # Average cycling speed in km/h
        }
        
        speed = transport_speeds.get(transport_mode, 40)
        travel_time_hours = distance_km / speed
        travel_time_minutes = int(travel_time_hours * 60)
        
        response_data = {
            'from': {
                'latitude': float(from_lat),
                'longitude': float(from_lng)
            },
            'to': {
                'latitude': float(to_lat),
                'longitude': float(to_lng)
            },
            'distance_km': round(distance_km, 2),
            'distance_type': 'straight_line',
            'transport_mode': transport_mode,
            'travel_time_minutes': travel_time_minutes,
            'travel_time_is_estimate': True,
            'travel_time_note': 'تقدير مبني على المسافة المستقيمة وسرعة متوسطة، وليس مسافة الطرق الفعلية',
            'travel_time_formatted': f"{travel_time_minutes // 60}h {travel_time_minutes % 60}m" if travel_time_minutes >= 60 else f"{travel_time_minutes}m"
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error calculating distance: {str(e)}")
        return JsonResponse({
            'error': 'Failed to calculate distance'
        }, status=500)


@rate_limit(max_requests=50, period=60)
@require_GET
def location_based_search_api(request):
    """
    API: Search properties near a specific location (workplace, university, etc.)
    Returns properties within a specified radius
    """
    latitude = request.GET.get('latitude')
    longitude = request.GET.get('longitude')
    property_type = request.GET.get('property_type', '')
    purpose = request.GET.get('transaction_type', '')
    max_price = request.GET.get('max_price', '')
    min_area = request.GET.get('min_area', '')

    lat, lat_error = parse_coordinate(latitude, 'latitude', 'lat')
    if lat_error:
        return JsonResponse({'error': lat_error}, status=400)
    lng, lng_error = parse_coordinate(longitude, 'longitude', 'lng')
    if lng_error:
        return JsonResponse({'error': lng_error}, status=400)
    radius_km, radius_error = parse_positive_number(
        request.GET.get('radius', 5.0), 'radius', 5.0, MAX_RADIUS_KM
    )
    if radius_error:
        return JsonResponse({'error': radius_error}, status=400)

    try:
        min_lat, max_lat, min_lng, max_lng = bounding_box(lat, lng, radius_km)

        # The client-facing name is transaction_type; the model field is purpose.
        property_query = public_properties().filter(
            latitude__gte=min_lat,
            latitude__lte=max_lat,
            longitude__gte=min_lng,
            longitude__lte=max_lng,
        )
        
        if property_type:
            property_query = property_query.filter(type=property_type)
        if purpose:
            property_query = property_query.filter(purpose=purpose)
        if max_price:
            price, price_error = parse_positive_number(max_price, 'max_price', None, None)
            if price_error:
                return JsonResponse({'error': price_error}, status=400)
            property_query = property_query.filter(price__lte=price)
        if min_area:
            area, area_error = parse_positive_number(min_area, 'min_area', None, None)
            if area_error:
                return JsonResponse({'error': area_error}, status=400)
            # Property keeps the legacy `area` column alongside `total_area`, and
            # stored rows only populate `area`.
            property_query = property_query.filter(
                Q(total_area__gte=area) | Q(total_area__isnull=True, area__gte=area)
            )
        
        # Filter by distance
        nearby_properties = []
        for property_obj in property_query.order_by('-is_featured', '-created_at')[:MAX_MAP_LIMIT]:
            distance = calculate_haversine_distance(
                lat, lng,
                float(property_obj.latitude),
                float(property_obj.longitude)
            )
            if distance <= radius_km:
                nearby_properties.append({
                    'id': property_obj.id,
                    'slug': property_obj.slug,
                    'title': property_obj.display_title,
                    'type': property_obj.type,
                    'purpose': property_obj.purpose,
                    'price': property_obj.price,
                    'currency': property_obj.currency,
                    'total_area': property_obj.total_area or property_obj.area,
                    'bedrooms': property_obj.bedrooms,
                    'bathrooms': property_obj.bathrooms,
                    'latitude': float(property_obj.latitude),
                    'longitude': float(property_obj.longitude),
                    'distance_km': round(distance, 2),
                    'governorate': property_obj.governorate,
                    'city': property_obj.city,
                    'district': property_obj.district,
                    'is_featured': property_obj.is_featured,
                    'image': property_obj.get_main_image(),
                })
        
        # Sort by distance
        nearby_properties.sort(key=lambda x: x['distance_km'])
        
        response_data = {
            'search_location': {
                'latitude': lat,
                'longitude': lng
            },
            'radius_km': radius_km,
            'distance_type': 'straight_line',
            'filters': {
                'property_type': property_type,
                'transaction_type': purpose,
                'max_price': max_price,
                'min_area': min_area,
            },
            'total_count': len(nearby_properties),
            'properties': nearby_properties
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error in location-based search: {str(e)}")
        return JsonResponse({
            'error': 'Failed to perform location-based search'
        }, status=500)


@require_GET
def area_comparison_api(request):
    """
    API: Compare multiple areas by prices and services
    Returns comparison data for selected areas
    """
    # Format: "governorate,city,district;governorate,city,district"
    raw_areas = [a.strip() for a in request.GET.get('areas', '').split(';') if a.strip()]

    if not raw_areas:
        return JsonResponse({
            'error': 'Missing required parameter: areas'
        }, status=400)

    # Each area costs two queries, so the list needs a ceiling.
    areas = raw_areas[:10]

    try:
        comparison_data = []
        
        for area_str in areas:
            parts = area_str.split(',')
            if len(parts) >= 2:
                governorate = parts[0].strip()
                city = parts[1].strip()
                district = parts[2].strip() if len(parts) > 2 else ''
                
                # Get area stats
                area_query = AreaStats.objects.filter(
                    governorate=governorate, city=city
                )
                if district:
                    area_query = area_query.filter(district=district)
                area_stats = area_query.first()
                
                # Get nearby amenities count
                if area_stats and area_stats.bounds_south:
                    amenity_count = Amenity.objects.filter(
                        governorate=governorate,
                        city=city
                    ).count()
                else:
                    amenity_count = 0
                
                comparison_data.append({
                    'governorate': governorate,
                    'city': city,
                    'district': district,
                    'avg_price': float(area_stats.avg_price) if area_stats and area_stats.avg_price else None,
                    'avg_price_per_sqm': float(area_stats.avg_price_per_sqm) if area_stats and area_stats.avg_price_per_sqm else None,
                    'total_properties': area_stats.total_properties if area_stats else 0,
                    'price_trend': area_stats.price_trend if area_stats else 'unknown',
                    'amenity_count': amenity_count,
                    'score': calculate_area_score(area_stats, amenity_count) if area_stats else 0
                })
        
        # Sort by score
        comparison_data.sort(key=lambda x: x['score'], reverse=True)
        
        response_data = {
            'areas': comparison_data,
            'total_areas': len(comparison_data)
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error comparing areas: {str(e)}")
        return JsonResponse({
            'error': 'Failed to compare areas'
        }, status=500)


@require_GET
def properties_on_map_api(request):
    """
    API: Get properties for map display with real-time updates
    Returns properties with coordinates for map rendering
    """
    governorate = request.GET.get('governorate')
    city = request.GET.get('city')
    property_type = request.GET.get('property_type', '')
    purpose = request.GET.get('transaction_type', '')

    limit, limit_error = parse_int(request.GET.get('limit', 100), 'limit', 100, MAX_MAP_LIMIT)
    if limit_error:
        return JsonResponse({'error': limit_error}, status=400)
    limit = int(limit)
    offset, offset_error = parse_int(request.GET.get('offset', 0), 'offset', 0, None)
    if offset_error:
        return JsonResponse({'error': offset_error}, status=400)
    offset = int(offset)

    # Bounds come from the Leaflet viewport as south,west,north,east.
    bounds = request.GET.get('bounds', '')
    
    # Generate cache key
    cache_key = get_cache_key('properties', governorate, city, property_type, purpose, limit, offset, bounds)
    cached_data = cache.get(cache_key)
    if cached_data:
        return JsonResponse(cached_data)
    
    try:
        # No select_related here: the payload uses no broker/owner field, and joining
        # Broker would also drag in subscription_plan, which this database lacks.
        property_query = public_properties()

        if governorate:
            property_query = property_query.filter(governorate=governorate)
        if city:
            property_query = property_query.filter(city=city)
        if property_type:
            property_query = property_query.filter(type=property_type)
        if purpose:
            property_query = property_query.filter(purpose=purpose)
        if bounds:
            parts = bounds.split(',')
            if len(parts) != 4:
                return JsonResponse(
                    {'error': 'bounds must be south,west,north,east'}, status=400
                )
            parsed = []
            for raw, name, kind in zip(
                parts, ('south', 'west', 'north', 'east'), ('lat', 'lng', 'lat', 'lng')
            ):
                value, error = parse_coordinate(raw, name, kind)
                if error:
                    return JsonResponse({'error': error}, status=400)
                parsed.append(value)
            south, west, north, east = parsed
            if south > north or west > east:
                return JsonResponse(
                    {'error': 'bounds corners are inverted'}, status=400
                )
            property_query = property_query.filter(
                latitude__gte=south, latitude__lte=north,
                longitude__gte=west, longitude__lte=east,
            )
        
        # Get total count efficiently (only once)
        total_count = property_query.count()
        
        # Get properties with pagination
        properties = property_query.order_by('-is_featured', '-created_at')[offset:offset + limit]
        
        # Format for map display
        map_properties = []
        for property_obj in properties:
            map_properties.append({
                'id': property_obj.id,
                'slug': property_obj.slug,
                'title': property_obj.display_title,
                'type': property_obj.type,
                'purpose': property_obj.purpose,
                'price': property_obj.price,
                'currency': property_obj.currency,
                'total_area': property_obj.total_area or property_obj.area,
                'bedrooms': property_obj.bedrooms,
                'bathrooms': property_obj.bathrooms,
                'latitude': float(property_obj.latitude),
                'longitude': float(property_obj.longitude),
                'governorate': property_obj.governorate,
                'city': property_obj.city,
                'district': property_obj.district,
                'is_featured': property_obj.is_featured,
                'created_at': property_obj.created_at.isoformat() if property_obj.created_at else None,
                'image': property_obj.get_main_image(),
            })
        
        response_data = {
            'properties': map_properties,
            'total_count': total_count,
            'limit': limit,
            'offset': offset,
            'has_more': total_count > offset + limit
        }
        
        # Cache for 5 minutes
        cache.set(cache_key, response_data, 300)
        
        return JsonResponse(response_data)
    
    except Exception:
        logger.exception("Error fetching properties for map")
        return JsonResponse({
            'error': 'Failed to fetch properties for map'
        }, status=500)


# Helper functions

def calculate_haversine_distance(lat1, lng1, lat2, lng2):
    """Calculate distance between two points using Haversine formula"""
    lat1, lng1 = math.radians(lat1), math.radians(lng1)
    lat2, lng2 = math.radians(lat2), math.radians(lng2)
    
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return 6371 * c  # Earth's radius in km


def calculate_area_score(area_stats, amenity_count):
    """Calculate a score for an area based on various factors"""
    if not area_stats:
        return 0
    
    score = 0
    
    # Price factor (lower is better, but normalized)
    if area_stats.avg_price:
        score += max(0, 100 - (area_stats.avg_price / 1000000))  # Normalize
    
    # Property availability
    score += min(area_stats.total_properties, 50)  # Cap at 50 points
    
    # Amenities
    score += min(amenity_count * 2, 30)  # Cap at 30 points
    
    # Price trend (rising areas get bonus)
    if area_stats.price_trend == 'rising':
        score += 10
    elif area_stats.price_trend == 'stable':
        score += 5
    
    return min(score, 100)  # Cap at 100