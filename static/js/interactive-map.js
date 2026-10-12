/**
 * Interactive Map JavaScript
 * Handles map initialization, API calls, markers, heatmaps, and user interactions
 */

let map;
let propertyMarkers = [];
let amenityMarkers = [];
let heatmapLayer = null;
let currentPropertyData = null;
let currentTileLayer = null;
let markerCluster = null;
let drawnItems = null;
let drawControl = null;
let routeLayer = null;
let userLocationMarker = null;
let currentPopupProperty = null;

// API Base URL
const API_BASE = '/api/map';

// Map styles
const MAP_STYLES = {
    dark: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
    light: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
    satellite: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    terrain: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png'
};

// Client-side cache
const cache = {
    data: {},
    set: function(key, value, ttl = 300000) { // 5 minutes default
        this.data[key] = {
            value: value,
            expiry: Date.now() + ttl
        };
    },
    get: function(key) {
        const item = this.data[key];
        if (!item) return null;
        if (Date.now() > item.expiry) {
            delete this.data[key];
            return null;
        }
        return item.value;
    },
    clear: function() {
        this.data = {};
    }
};

// Initialize map when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    initializeMap();
    setupEventListeners();
    loadInitialData();
});

/**
 * Initialize Leaflet map
 */
function initializeMap() {
    // Check if Leaflet is loaded
    if (typeof L === 'undefined') {
        console.error('Leaflet is not loaded!');
        showNotification('خطأ: مكتبة الخريطة لم يتم تحميلها', 'error');
        return;
    }

    // Check if map container exists
    const mapContainer = document.getElementById('map');
    if (!mapContainer) {
        console.error('Map container not found!');
        showNotification('خطأ: حاوية الخريطة غير موجودة', 'error');
        return;
    }

    // Default center on Iraq
    const defaultCenter = [33.3152, 44.3661]; // Baghdad coordinates
    const defaultZoom = 6;

    try {
        map = L.map('map').setView(defaultCenter, defaultZoom);

        // Add dark-themed tile layer (default)
        currentTileLayer = L.tileLayer(MAP_STYLES.dark, {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 19
        }).addTo(map);

        // Add scale control
        L.control.scale({
            imperial: false,
            metric: true
        }).addTo(map);

        // Setup draw events
        setupDrawEvents();

        console.log('Map initialized successfully');
    } catch (error) {
        console.error('Error initializing map:', error);
        showNotification('خطأ في تهيئة الخريطة: ' + error.message, 'error');
    }
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Settings dropdown toggle
    const settingsToggle = document.getElementById('settings-toggle');
    const settingsMenu = document.getElementById('settings-menu');
    
    if (settingsToggle && settingsMenu) {
        settingsToggle.addEventListener('click', function(e) {
            e.stopPropagation();
            settingsMenu.classList.toggle('show');
        });
        
        // Close menu when clicking outside
        document.addEventListener('click', function(e) {
            if (!settingsMenu.contains(e.target) && !settingsToggle.contains(e.target)) {
                settingsMenu.classList.remove('show');
            }
        });
    }

    // Bind every control defensively: a single missing element used to throw and
    // abandon all the listeners declared after it.
    const bind = (id, event, handler) => {
        const el = document.getElementById(id);
        if (!el) {
            console.warn(`Missing map control: #${id}`);
            return;
        }
        el.addEventListener(event, handler);
    };

    // Sidebar toggle
    bind('toggle-sidebar', 'click', toggleSidebar);
    bind('close-sidebar', 'click', toggleSidebar);

    // Search button
    bind('search-btn', 'click', performSearch);

    // Location search
    bind('use-location-btn', 'click', getCurrentLocation);
    bind('location-search-btn', 'click', performLocationSearch);

    // Radius slider
    bind('radius-slider', 'input', function(e) {
        const label = document.getElementById('radius-value');
        if (label) label.textContent = e.target.value + ' كم';
    });

    // Map layers toggles
    bind('heatmap-toggle', 'change', toggleHeatmap);
    bind('amenities-toggle', 'change', toggleAmenities);
    bind('markers-toggle', 'change', togglePropertyMarkers);
    bind('price-labels-toggle', 'change', togglePriceLabels);

    // Map style selector
    bind('map-style-select', 'change', changeMapStyle);

    // Drawing tools
    bind('draw-polygon-btn', 'click', () => enableDrawing('polygon'));
    bind('draw-circle-btn', 'click', () => enableDrawing('circle'));
    bind('draw-rectangle-btn', 'click', () => enableDrawing('rectangle'));
    bind('clear-drawings-btn', 'click', clearDrawings);
    bind('search-in-area-btn', 'click', searchInDrawnArea);

    // Favorite areas
    bind('save-current-area-btn', 'click', saveCurrentArea);

    // Map controls
    bind('clear-routes', 'click', clearRoutes);
    bind('export-map', 'click', exportMap);

    // Popup controls
    bind('close-popup', 'click', hidePropertyPopup);
    bind('popup-favorite-btn', 'click', toggleFavorite);
    bind('popup-directions-btn', 'click', getDirectionsToProperty);

    // Amenity checkboxes
    document.querySelectorAll('.amenity-checkbox').forEach(checkbox => {
        checkbox.addEventListener('change', updateAmenityMarkers);
    });

    // Map controls
    bind('clear-filters', 'click', clearFilters);
    bind('refresh-map', 'click', refreshMap);

    // Area comparison
    bind('compare-areas-btn', 'click', compareAreas);

    // Map click to hide popup
    if (map) {
        map.on('click', hidePropertyPopup);
    }
}

/**
 * Load initial data
 */
function loadInitialData() {
    showLoading();
    
    // Load properties for default view
    loadPropertiesOnMap();
    
    // Load area statistics
    loadAreaStatistics();
    
    // Load favorite areas
    loadFavoriteAreas();

    // Each loader hides the spinner once its own request settles, so there is no
    // synchronous hideLoading() here.
}

/**
 * Toggle sidebar visibility
 */
function toggleSidebar() {
    const sidebar = document.querySelector('.map-sidebar');
    sidebar.classList.toggle('collapsed');
}

/**
 * Perform property search
 */
function performSearch() {
    showLoading();
    
    const governorate = document.getElementById('governorate-select').value;
    const city = document.getElementById('city-input').value;
    const propertyType = document.getElementById('property-type-select').value;
    const transactionType = document.getElementById('transaction-type-select').value;
    const maxPrice = document.getElementById('max-price-input').value;
    const minArea = document.getElementById('min-area-input').value;

    // Build API URL
    let apiUrl = `${API_BASE}/properties/?limit=100`;
    
    if (governorate) apiUrl += `&governorate=${encodeURIComponent(governorate)}`;
    if (city) apiUrl += `&city=${encodeURIComponent(city)}`;
    if (propertyType) apiUrl += `&property_type=${encodeURIComponent(propertyType)}`;
    if (transactionType) apiUrl += `&transaction_type=${encodeURIComponent(transactionType)}`;
    if (maxPrice) apiUrl += `&max_price=${encodeURIComponent(maxPrice)}`;
    if (minArea) apiUrl += `&min_area=${encodeURIComponent(minArea)}`;

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.properties && Array.isArray(data.properties)) {
                displayPropertiesOnMap(data.properties);
                loadAreaStatistics(governorate, city);
                
                // Zoom to fit all markers
                if (data.properties.length > 0) {
                    const bounds = L.latLngBounds(
                        data.properties.map(p => [p.latitude, p.longitude])
                    );
                    map.fitBounds(bounds, { padding: [50, 50] });
                    showNotification(`تم العثور على ${data.properties.length} عقار`, 'success');
                } else {
                    showNotification('لم يتم العثور على عقارات مطابقة', 'info');
                }
            } else if (data.error) {
                console.error('API Error:', data.error);
                showNotification('خطأ في البحث: ' + data.error, 'error');
            } else {
                console.error('Invalid data format:', data);
                showNotification('خطأ في تنسيق البيانات', 'error');
            }
        })
        .catch(error => {
            console.error('Error searching properties:', error);
            showNotification('حدث خطأ أثناء البحث. يرجى المحاولة مرة أخرى', 'error');
        })
        .finally(() => {
            hideLoading();
        });
}

/**
 * Get current user location
 */
function getCurrentLocation() {
    if (navigator.geolocation) {
        showLoading();
        navigator.geolocation.getCurrentPosition(
            (position) => {
                const lat = position.coords.latitude;
                const lng = position.coords.longitude;
                
                document.getElementById('lat-input').value = lat;
                document.getElementById('lng-input').value = lng;
                
                // Center map on user location
                map.setView([lat, lng], 13);
                
                // Remove existing user marker if exists
                if (window.userMarker) {
                    map.removeLayer(window.userMarker);
                }
                
                // Add user marker
                window.userMarker = L.marker([lat, lng], {
                    icon: L.divIcon({
                        className: 'user-location-marker',
                        html: '🎯',
                        iconSize: [30, 30],
                        iconAnchor: [15, 15]
                    })
                }).addTo(map);
                
                hideLoading();
                showNotification('تم تحديد موقعك بنجاح', 'success');
            },
            (error) => {
                hideLoading();
                let errorMessage = 'فشل في تحديد الموقع. يرجى إدخال الإحداثيات يدوياً';
                
                if (error.code === error.PERMISSION_DENIED) {
                    errorMessage = 'تم رفض إذن تحديد الموقع. يرجى تفعيله في إعدادات المتصفح';
                } else if (error.code === error.POSITION_UNAVAILABLE) {
                    errorMessage = 'معلومات الموقع غير متوفرة';
                } else if (error.code === error.TIMEOUT) {
                    errorMessage = 'انتهت مهلة تحديد الموقع';
                }
                
                showNotification(errorMessage, 'error');
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0
            }
        );
    } else {
        showNotification('المتصفح لا يدعم تحديد الموقع', 'error');
    }
}

/**
 * Perform location-based search
 */
function performLocationSearch() {
    const lat = document.getElementById('lat-input').value;
    const lng = document.getElementById('lng-input').value;
    const radius = document.getElementById('radius-slider').value;

    if (!lat || !lng) {
        showNotification('يرجى إدخال الإحداثيات', 'error');
        return;
    }

    showLoading();

    const apiUrl = `${API_BASE}/location-search/?latitude=${lat}&longitude=${lng}&radius_km=${radius}`;

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.properties && Array.isArray(data.properties)) {
                displayPropertiesOnMap(data.properties);
                
                // Draw radius circle
                if (window.radiusCircle) {
                    map.removeLayer(window.radiusCircle);
                }
                window.radiusCircle = L.circle([lat, lng], {
                    radius: radius * 1000, // Convert km to meters
                    color: '#FF7A00',
                    fillColor: '#FF7A00',
                    fillOpacity: 0.1
                }).addTo(map);
                
                // Center map on search location
                map.setView([lat, lng], 12);
                
                showNotification(`تم العثور على ${data.properties.length} عقار`, 'success');
            } else if (data.error) {
                console.error('API Error:', data.error);
                showNotification('خطأ في البحث: ' + data.error, 'error');
            } else {
                console.error('Invalid data format:', data);
                showNotification('خطأ في تنسيق البيانات', 'error');
            }
        })
        .catch(error => {
            console.error('Error in location search:', error);
            showNotification('حدث خطأ أثناء البحث. يرجى المحاولة مرة أخرى', 'error');
        })
        .finally(() => {
            hideLoading();
        });
}

/**
 * Load properties on map
 */
function loadPropertiesOnMap() {
    const apiUrl = `${API_BASE}/properties/?limit=100`;
    
    // Check cache first
    const cachedData = cache.get(apiUrl);
    if (cachedData) {
        console.log('Using cached properties data');
        displayPropertiesOnMap(cachedData.properties);
        hideLoading();
        return;
    }

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.properties && Array.isArray(data.properties)) {
                // Cache the response
                cache.set(apiUrl, data, 300000); // 5 minutes
                displayPropertiesOnMap(data.properties);
            } else if (data.error) {
                console.error('API Error:', data.error);
                showNotification('خطأ في تحميل العقارات: ' + data.error, 'error');
            } else {
                console.error('Invalid data format:', data);
                showNotification('خطأ في تنسيق البيانات', 'error');
            }
        })
        .catch(error => {
            console.error('Error loading properties:', error);
            showNotification('فشل تحميل العقارات. يرجى المحاولة مرة أخرى', 'error');
        });
}

/**
 * Display properties on map
 */
function displayPropertiesOnMap(properties) {
    // Clear existing markers
    clearPropertyMarkers();

    let validProperties = 0;
    let invalidProperties = 0;

    // Use requestAnimationFrame for smoother rendering
    requestAnimationFrame(() => {
        const markers = [];
        
        properties.forEach((property, index) => {
            // Validate coordinates
            if (property.latitude && property.longitude && 
                !isNaN(property.latitude) && !isNaN(property.longitude) &&
                property.latitude >= -90 && property.latitude <= 90 &&
                property.longitude >= -180 && property.longitude <= 180) {
                
                const marker = createPropertyMarker(property);
                markers.push(marker);
                propertyMarkers.push(marker);
                validProperties++;
            } else {
                invalidProperties++;
                console.warn('Invalid coordinates for property:', property.id, property);
            }
        });

        // Use marker clustering for better performance with many markers
        if (typeof L.markerClusterGroup !== 'undefined' && markers.length > 50) {
            if (markerCluster) {
                map.removeLayer(markerCluster);
            }
            markerCluster = L.markerClusterGroup({
                showCoverageOnHover: false,
                maxClusterRadius: 80,
                spiderfyOnMaxZoom: true,
                spiderfyDistanceMultiplier: 2
            });
            markerCluster.addLayers(markers);
            map.addLayer(markerCluster);
            console.log('Using marker clustering for', markers.length, 'properties');
        } else {
            // Add markers individually if clustering not available or few markers
            markers.forEach(marker => marker.addTo(map));
        }

        currentPropertyData = properties;
        
        if (invalidProperties > 0) {
            console.log(`Displayed ${validProperties} properties, skipped ${invalidProperties} with invalid coordinates`);
        }
    });
}

/**
 * Create property marker
 */
function createPropertyMarker(property) {
    const isFeatured = property.is_featured;
    const markerSize = isFeatured ? 30 : 24;
    
    // Custom HTML marker with price label
    const priceLabel = document.getElementById('price-labels-toggle')?.checked 
        ? `<div class="marker-price">${formatPrice(property.price)}</div>` 
        : '';
    
    const icon = L.divIcon({
        className: `property-marker ${isFeatured ? 'featured' : ''}`,
        iconSize: [markerSize, markerSize],
        iconAnchor: [markerSize/2, markerSize/2],
        html: `<div class="marker-icon"></div>${priceLabel}`
    });

    const marker = L.marker([property.latitude, property.longitude], { icon });
    
    // Add click event
    marker.on('click', () => showPropertyPopup(property));
    
    return marker;
}

/**
 * Show property popup
 */
function showPropertyPopup(property) {
    const popup = document.getElementById('property-popup');
    currentPopupProperty = property;
    
    // Update popup content
    document.getElementById('popup-title').textContent = property.title;
    document.getElementById('popup-price').textContent = formatPrice(property.price);
    document.getElementById('popup-currency').textContent = property.currency === 'USD' ? 'دولار' : 'دينار';
    document.getElementById('popup-location').textContent = `${property.governorate} - ${property.city}`;
    document.getElementById('popup-type').textContent = getPropertyTypeDisplay(property.type);
    document.getElementById('popup-area').textContent = property.total_area ? `${property.total_area} م²` : '-';
    document.getElementById('popup-bedrooms').textContent = property.bedrooms || '-';
    document.getElementById('popup-bathrooms').textContent = property.bathrooms || '-';
    
    // Set image
    const image = document.getElementById('popup-image');
    if (property.image) {
        image.src = property.image;
    } else {
        image.src = '/static/img/placeholder-property.svg';
    }
    
    // Set view button link
    document.getElementById('popup-view-btn').href = `/property/${property.slug}/`;

    renderFavoriteButton();
    
    // Show popup
    popup.classList.remove('hidden');
    
    // Center map on property
    map.setView([property.latitude, property.longitude], 15);
}

/**
 * Hide property popup
 */
function hidePropertyPopup() {
    document.getElementById('property-popup').classList.add('hidden');
    currentPopupProperty = null;
}

/**
 * Remove any drawn route from the map
 */
function clearRoutes() {
    if (routeLayer) {
        map.removeLayer(routeLayer);
        routeLayer = null;
    }
    showNotification('تم مسح المسارات', 'success');
}

/**
 * Hand the caller off to OpenStreetMap routing for the popup's property.
 * We do not invent an ETA here: real road routing belongs to the router.
 */
function getDirectionsToProperty() {
    if (!currentPopupProperty) {
        showNotification('اختر عقاراً أولاً لتحديد المسار', 'error');
        return;
    }

    const { latitude, longitude } = currentPopupProperty;
    const url = `https://www.openstreetmap.org/directions?to=${latitude}%2C${longitude}`;
    window.open(url, '_blank', 'noopener,noreferrer');
}

/**
 * Download the listings currently on the map as GeoJSON.
 */
function exportMap() {
    const features = (currentPropertyData || []).map(property => ({
        type: 'Feature',
        geometry: {
            type: 'Point',
            coordinates: [Number(property.longitude), Number(property.latitude)]
        },
        properties: {
            id: property.id,
            title: property.title,
            price: property.price,
            currency: property.currency,
            type: property.type,
            governorate: property.governorate,
            city: property.city,
            district: property.district,
            url: `${window.location.origin}/property/${property.slug}/`
        }
    }));

    if (!features.length) {
        showNotification('لا توجد نتائج للتصدير', 'error');
        return;
    }

    const blob = new Blob(
        [JSON.stringify({ type: 'FeatureCollection', features }, null, 2)],
        { type: 'application/geo+json;charset=utf-8' }
    );
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'dalal-map-results.geojson';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
    showNotification(`تم تصدير ${features.length} نتيجة`, 'success');
}

/**
 * Toggle heatmap layer
 */
function toggleHeatmap() {
    const showHeatmap = document.getElementById('heatmap-toggle').checked;
    
    if (showHeatmap) {
        loadHeatmap();
    } else if (heatmapLayer) {
        map.removeLayer(heatmapLayer);
        heatmapLayer = null;
    }
}

/**
 * Load heatmap data
 */
function loadHeatmap() {
    const governorate = document.getElementById('governorate-select').value || 'بغداد';
    const city = document.getElementById('city-input').value || 'بغداد';
    
    const apiUrl = `${API_BASE}/heatmap/?governorate=${encodeURIComponent(governorate)}&city=${encodeURIComponent(city)}`;

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.data && Array.isArray(data.data) && data.data.length > 0) {
                displayHeatmap(data.data);
            } else if (data.error) {
                console.error('API Error:', data.error);
                showNotification('خطأ في تحميل الخريطة الحرارية: ' + data.error, 'error');
            } else {
                console.log('No heatmap data available for this area');
                // Don't show error for missing heatmap data, it's normal
            }
        })
        .catch(error => {
            console.error('Error loading heatmap:', error);
            showNotification('فشل تحميل الخريطة الحرارية', 'error');
        });
}

/**
 * Display heatmap on map
 */
function displayHeatmap(heatmapData) {
    // Remove existing heatmap
    if (heatmapLayer) {
        map.removeLayer(heatmapLayer);
    }

    // Create rectangles for heatmap cells
    const rectangles = heatmapData.map(cell => {
        const bounds = [
            [cell.lat_min, cell.lng_min],
            [cell.lat_max, cell.lng_max]
        ];
        
        // Color based on price value
        const normalizedValue = cell.value / 10000000; // Normalize for color
        const color = getPriceColor(normalizedValue);
        
        return L.rectangle(bounds, {
            color: color,
            fillColor: color,
            fillOpacity: 0.4,
            weight: 1
        }).bindPopup(`متوسط السعر: ${formatPrice(cell.value)}`);
    });

    // Create layer group
    heatmapLayer = L.layerGroup(rectangles);
    heatmapLayer.addTo(map);
}

/**
 * Get color based on price value
 */
function getPriceColor(normalizedValue) {
    // Red for high prices, green for low prices
    if (normalizedValue > 0.8) return '#ff4444';
    if (normalizedValue > 0.6) return '#ff8800';
    if (normalizedValue > 0.4) return '#ffcc00';
    if (normalizedValue > 0.2) return '#88ff00';
    return '#00ff44';
}

/**
 * Toggle amenities layer
 */
function toggleAmenities() {
    const showAmenities = document.getElementById('amenities-toggle').checked;
    
    if (showAmenities) {
        updateAmenityMarkers();
    } else {
        clearAmenityMarkers();
    }
}

/**
 * Update amenity markers
 */
function updateAmenityMarkers() {
    const showAmenities = document.getElementById('amenities-toggle').checked;
    if (!showAmenities) return;

    // Get selected amenity types
    const selectedTypes = Array.from(document.querySelectorAll('.amenity-checkbox:checked'))
        .map(cb => cb.value);

    if (selectedTypes.length === 0) {
        clearAmenityMarkers();
        return;
    }

    // Get current map center and bounds
    const center = map.getCenter();
    const radius = 5; // 5km radius

    const apiUrl = `${API_BASE}/nearby-amenities/?latitude=${center.lat}&longitude=${center.lng}&radius=${radius}&types=${selectedTypes.join(',')}`;

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.amenities && Array.isArray(data.amenities)) {
                displayAmenities(data.amenities);
            } else if (data.error) {
                console.error('API Error:', data.error);
                showNotification('خطأ في تحميل المرافق: ' + data.error, 'error');
            } else {
                console.log('No amenities data available');
            }
        })
        .catch(error => {
            console.error('Error loading amenities:', error);
            showNotification('فشل تحميل المرافق', 'error');
        });
}

/**
 * Display amenities on map
 */
function displayAmenities(amenities) {
    clearAmenityMarkers();

    amenities.forEach(amenity => {
        const icon = getAmenityIcon(amenity.type);
        const marker = L.marker([amenity.latitude, amenity.longitude], {
            icon: L.divIcon({
                className: 'amenity-marker',
                html: icon,
                iconSize: [30, 30],
                iconAnchor: [15, 15]
            })
        });

        marker.bindPopup(`
            <strong>${amenity.name}</strong><br>
            ${amenity.type_display}<br>
            المسافة: ${amenity.distance_km} كم
        `);

        amenityMarkers.push(marker);
        marker.addTo(map);
    });
}

/**
 * Get amenity icon
 */
function getAmenityIcon(type) {
    const icons = {
        'school': '🏫',
        'hospital': '🏥',
        'clinic': '🏥',
        'university': '🎓',
        'market': '🏪',
        'mall': '🏬',
        'supermarket': '🏪',
        'mosque': '🕌',
        'church': '⛪',
        'park': '🌳',
        'gas_station': '⛽',
        'bank': '🏦',
        'atm': '🏧',
        'pharmacy': '💊',
        'restaurant': '🍽️',
        'cafe': '☕',
        'gym': '🏋️',
        'airport': '✈️',
        'train_station': '🚂',
        'bus_station': '🚌',
        'other': '📍'
    };
    return icons[type] || '📍';
}

/**
 * Toggle property markers
 */
function togglePropertyMarkers() {
    const showMarkers = document.getElementById('markers-toggle').checked;
    
    propertyMarkers.forEach(marker => {
        if (showMarkers) {
            marker.addTo(map);
        } else {
            map.removeLayer(marker);
        }
    });
}

/**
 * Change map style
 */
function changeMapStyle() {
    const style = document.getElementById('map-style-select').value;
    
    if (currentTileLayer) {
        map.removeLayer(currentTileLayer);
    }
    
    const attribution = style === 'satellite' 
        ? 'Tiles &copy; Esri'
        : style === 'terrain'
        ? '&copy; <a href="https://opentopomap.org">OpenTopoMap</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>';
    
    currentTileLayer = L.tileLayer(MAP_STYLES[style], {
        attribution: attribution,
        subdomains: style === 'dark' || style === 'light' ? 'abcd' : undefined,
        maxZoom: 19
    }).addTo(map);
    
    showNotification('تم تغيير نمط الخريطة', 'success');
}

/**
 * Toggle price labels on markers
 */
function togglePriceLabels() {
    const showLabels = document.getElementById('price-labels-toggle').checked;
    
    // Clear and recreate markers with/without price labels
    if (currentPropertyData) {
        displayPropertiesOnMap(currentPropertyData);
    }
    
    showNotification(showLabels ? 'تم تفعيل عرض الأسعار' : 'تم إخفاء الأسعار', 'success');
}

/**
 * Clear property markers
 */
function clearPropertyMarkers() {
    // Remove marker cluster if exists
    if (markerCluster) {
        map.removeLayer(markerCluster);
        markerCluster = null;
    }
    
    // Remove individual markers
    propertyMarkers.forEach(marker => map.removeLayer(marker));
    propertyMarkers = [];
}

/**
 * Clear amenity markers
 */
function clearAmenityMarkers() {
    amenityMarkers.forEach(marker => map.removeLayer(marker));
    amenityMarkers = [];
}

/**
 * Clear all filters
 */
function clearFilters() {
    document.getElementById('governorate-select').value = '';
    document.getElementById('city-input').value = '';
    document.getElementById('property-type-select').value = '';
    document.getElementById('transaction-type-select').value = '';
    document.getElementById('max-price-input').value = '';
    document.getElementById('min-area-input').value = '';
    document.getElementById('lat-input').value = '';
    document.getElementById('lng-input').value = '';
    document.getElementById('radius-slider').value = 5;
    document.getElementById('radius-value').textContent = '5 كم';
    
    // Reset amenity checkboxes
    document.querySelectorAll('.amenity-checkbox').forEach(cb => {
        cb.checked = cb.value === 'school' || cb.value === 'hospital' || cb.value === 'market';
    });

    // Reset map view
    map.setView([33.3152, 44.3661], 6);
    
    // Reload initial data
    loadInitialData();
    
    showNotification('تم مسح الفلاتر', 'success');
}

/**
 * Refresh map
 */
function refreshMap() {
    // Drop the client cache, otherwise this reloads the same cached payload.
    // Note: the server keeps its own 5-minute cache per query, so very recent
    // changes can still be absent from the response.
    cache.clear();
    showLoading();
    loadInitialData();
    showNotification('تم تحديث الخريطة', 'success');
}

/**
 * Load area statistics
 */
function loadAreaStatistics(governorate = '', city = '') {
    let apiUrl = `${API_BASE}/area-stats/`;
    
    if (governorate) apiUrl += `?governorate=${encodeURIComponent(governorate)}`;
    if (city) apiUrl += `&city=${encodeURIComponent(city)}`;

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.areas && Array.isArray(data.areas) && data.areas.length > 0) {
                const stats = data.areas[0];
                document.getElementById('avg-price').textContent = formatPrice(stats.avg_price);
                document.getElementById('property-count').textContent = stats.total_properties;
                document.getElementById('price-trend').textContent = getPriceTrendDisplay(stats.price_trend);
            } else if (data.error) {
                console.error('API Error:', data.error);
            } else {
                // No stats available, clear display
                document.getElementById('avg-price').textContent = '-';
                document.getElementById('property-count').textContent = '-';
                document.getElementById('price-trend').textContent = '-';
            }
        })
        .catch(error => {
            console.error('Error loading area stats:', error);
        });
}

/**
 * Compare areas
 */
function compareAreas() {
    const governorate = document.getElementById('governorate-select').value;
    const city = document.getElementById('city-input').value;
    
    if (!governorate || !city) {
        showNotification('يرجى تحديد المحافظة والمدينة أولاً', 'error');
        return;
    }

    const apiUrl = `${API_BASE}/area-comparison/?areas=${encodeURIComponent(governorate + ',' + city)}`;

    fetch(apiUrl)
        .then(response => response.json())
        .then(data => {
            displayComparisonResults(data.areas);
        })
        .catch(error => {
            console.error('Error comparing areas:', error);
            showNotification('حدث خطأ أثناء مقارنة المناطق', 'error');
        });
}

/**
 * Display comparison results
 */
function displayComparisonResults(areas) {
    const resultsDiv = document.getElementById('comparison-results');
    resultsDiv.innerHTML = '';
    resultsDiv.classList.remove('hidden');

    areas.forEach(area => {
        const item = document.createElement('div');
        item.className = 'comparison-item';
        item.innerHTML = `
            <div class="comparison-name">${area.city} - ${area.district || 'الكل'}</div>
            <div class="comparison-score">
                <span>التقييم: ${area.score}/100</span>
                <div class="score-bar">
                    <div class="score-fill" style="width: ${area.score}%"></div>
                </div>
            </div>
            <div class="comparison-score">
                <span>متوسط السعر: ${formatPrice(area.avg_price)}</span>
            </div>
            <div class="comparison-score">
                <span>عدد العقارات: ${area.total_properties}</span>
            </div>
        `;
        resultsDiv.appendChild(item);
    });
}

/**
 * Read a usable CSRF token for this page.
 */
function getMapCsrfToken() {
    // base.html puts {% csrf_token %} inside a meta content attribute, which the
    // HTML parser truncates to '<input type=', so the shared getCsrfToken() helper
    // returns that garbage. Read a real form input or the cookie instead.
    const field = document.querySelector('input[name=csrfmiddlewaretoken]');
    if (field && field.value) return field.value;
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (match) return decodeURIComponent(match[1]);
    return '';
}

/**
 * Save or unsave the property open in the popup.
 */
function toggleFavorite() {
    if (!currentPopupProperty) {
        showNotification('اختر عقاراً أولاً', 'error');
        return;
    }

    const btn = document.getElementById('popup-favorite-btn');
    const propertyId = currentPopupProperty.id;
    btn.disabled = true;

    fetch(`/explore/save/${propertyId}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getMapCsrfToken() },
        credentials: 'same-origin'
    })
        .then(response => {
            // @login_required answers an AJAX call with a redirect to the login page.
            if (response.redirected && response.url.includes('/login')) {
                throw new Error('auth-required');
            }
            if (response.status === 403) throw new Error('csrf');
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return response.json();
        })
        .then(data => {
            // Remember the choice for this session; the shared map cache cannot
            // carry per-user state, so a page reload starts from a neutral label.
            currentPopupProperty.isSaved = data.saved;
            renderFavoriteButton();
            showNotification(
                data.saved ? 'تم إضافة العقار إلى المفضلة' : 'تم إزالة العقار من المفضلة',
                'success'
            );
        })
        .catch(error => {
            if (error.message === 'auth-required') {
                showNotification('يجب تسجيل الدخول للحفظ', 'error');
            } else if (error.message === 'csrf') {
                showNotification('انتهت صلاحية الجلسة، يرجى إعادة تسجيل الدخول', 'error');
            } else {
                console.error('Error saving property:', error);
                showNotification('فشل الحفظ في المفضلة', 'error');
            }
        })
        .finally(() => {
            btn.disabled = false;
        });
}

function renderFavoriteButton() {
    const btn = document.getElementById('popup-favorite-btn');
    if (!btn) return;
    btn.textContent = currentPopupProperty && currentPopupProperty.isSaved
        ? '❤️ إلغاء الحفظ'
        : '❤️ حفظ';
}

/**
 * Show loading indicator
 */
function showLoading() {
    document.getElementById('map-loading').classList.remove('hidden');
}

/**
 * Hide loading indicator
 */
function hideLoading() {
    document.getElementById('map-loading').classList.add('hidden');
}

/**
 * Show notification
 */
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        left: 50%;
        transform: translateX(-50%);
        padding: 15px 25px;
        background: ${type === 'error' ? '#ff4444' : type === 'success' ? '#00C851' : '#33b5e5'};
        color: white;
        border-radius: 8px;
        z-index: 10000;
        animation: slideDown 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideUp 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * Format price
 */
function formatPrice(price) {
    if (!price) return '-';
    return new Intl.NumberFormat('ar-IQ').format(price);
}

/**
 * Get property type display
 */
function getPropertyTypeDisplay(type) {
    const types = {
        'apartment': 'شقة',
        'house': 'فيلا',
        'land': 'أرض',
        'commercial': 'تجاري',
        'office': 'مكتب',
        'villa': 'فيلا'
    };
    return types[type] || type;
}

/**
 * Get price trend display
 */
function getPriceTrendDisplay(trend) {
    const trends = {
        'rising': '📈 ارتفاع',
        'falling': '📉 انخفاض',
        'stable': '➡️ مستقر'
    };
    return trends[trend] || trend;
}

/**
 * Enable drawing tool
 */
function enableDrawing(type) {
    if (typeof L.Draw === 'undefined') {
        showNotification('مكتبة الرسم غير متوفرة', 'error');
        return;
    }

    // Initialize drawn items if not exists
    if (!drawnItems) {
        drawnItems = new L.FeatureGroup();
        map.addLayer(drawnItems);
    }

    // Initialize draw control if not exists
    if (!drawControl) {
        drawControl = new L.Control.Draw({
            edit: {
                featureGroup: drawnItems,
                remove: true
            },
            draw: {
                polygon: {
                    allowIntersection: false,
                    showArea: true
                },
                circle: true,
                rectangle: true,
                marker: false,
                circlemarker: false,
                polyline: false
            }
        });
        map.addControl(drawControl);
    }

    // Trigger specific drawing tool
    const drawHandlers = {
        'polygon': new L.Draw.Polygon(map, drawControl.options.draw.polygon),
        'circle': new L.Draw.Circle(map, drawControl.options.draw.circle),
        'rectangle': new L.Draw.Rectangle(map, drawControl.options.draw.rectangle)
    };

    if (drawHandlers[type]) {
        drawHandlers[type].enable();
        showNotification('انقر على الخريطة لبدء الرسم', 'info');
    }
}

/**
 * Clear all drawings
 */
function clearDrawings() {
    if (drawnItems) {
        drawnItems.clearLayers();
        document.getElementById('area-measurement').classList.add('hidden');
        showNotification('تم مسح جميع الرسومات', 'success');
    }
}

/**
 * Search in drawn area
 */
function searchInDrawnArea() {
    if (!drawnItems || drawnItems.getLayers().length === 0) {
        showNotification('يرجى رسم منطقة أولاً', 'error');
        return;
    }

    const layers = drawnItems.getLayers();
    const layer = layers[0]; // Use the first drawn shape
    
    let bounds;

    if (layer instanceof L.Circle) {
        bounds = layer.getBounds();
    } else {
        bounds = layer.getBounds();
    }

    // Calculate center and approximate radius
    const center = bounds.getCenter();
    const northEast = bounds.getNorthEast();
    const radiusKm = center.distanceTo(northEast) / 1000;

    // Use location-based search
    const apiUrl = `${API_BASE}/location-search/?latitude=${center.lat}&longitude=${center.lng}&radius_km=${radiusKm}`;

    showLoading();
    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.properties && Array.isArray(data.properties)) {
                displayPropertiesOnMap(data.properties);
                map.fitBounds(bounds, { padding: [50, 50] });
                showNotification(`تم العثور على ${data.properties.length} عقار في المنطقة المرسومة`, 'success');
            } else {
                showNotification('لم يتم العثور على عقارات في هذه المنطقة', 'info');
            }
        })
        .catch(error => {
            console.error('Error searching in area:', error);
            showNotification('فشل البحث في المنطقة', 'error');
        })
        .finally(() => {
            hideLoading();
        });
}

/**
 * Setup draw event listeners
 */
function setupDrawEvents() {
    if (typeof L.Draw === 'undefined') return;

    map.on(L.Draw.Event.CREATED, function (e) {
        const layer = e.layer;
        drawnItems.addLayer(layer);

        // Calculate and display area
        let area = 0;
        let perimeter = 0;

        if (layer instanceof L.Polygon) {
            area = L.GeometryUtil.geodesicArea(layer.getLatLngs()[0]);
            perimeter = calculatePerimeter(layer.getLatLngs()[0]);
        } else if (layer instanceof L.Circle) {
            area = Math.PI * Math.pow(layer.getRadius(), 2);
            perimeter = 2 * Math.PI * layer.getRadius();
        } else if (layer instanceof L.Rectangle) {
            const bounds = layer.getBounds();
            const lat1 = bounds.getSouth();
            const lat2 = bounds.getNorth();
            const lng1 = bounds.getWest();
            const lng2 = bounds.getEast();
            area = calculateRectangleArea(lat1, lat2, lng1, lng2);
        }

        // Display measurements
        document.getElementById('area-measurement').classList.remove('hidden');
        document.getElementById('measured-area').textContent = formatArea(area);
        document.getElementById('measured-perimeter').textContent = formatDistance(perimeter);
    });
}

/**
 * Calculate perimeter of polygon
 */
function calculatePerimeter(latlngs) {
    let perimeter = 0;
    for (let i = 0; i < latlngs.length; i++) {
        const j = (i + 1) % latlngs.length;
        perimeter += latlngs[i].distanceTo(latlngs[j]);
    }
    return perimeter;
}

/**
 * Calculate rectangle area
 */
function calculateRectangleArea(lat1, lat2, lng1, lng2) {
    const p1 = L.latLng(lat1, lng1);
    const p2 = L.latLng(lat1, lng2);
    const p3 = L.latLng(lat2, lng1);
    const width = p1.distanceTo(p2);
    const height = p1.distanceTo(p3);
    return width * height;
}

/**
 * Format area for display
 */
function formatArea(area) {
    if (area >= 1000000) {
        return (area / 1000000).toFixed(2) + ' كم²';
    } else if (area >= 10000) {
        return (area / 10000).toFixed(2) + ' هكتار';
    } else {
        return area.toFixed(2) + ' م²';
    }
}

/**
 * Format distance for display
 */
function formatDistance(distance) {
    if (distance >= 1000) {
        return (distance / 1000).toFixed(2) + ' كم';
    } else {
        return distance.toFixed(2) + ' م';
    }
}

/**
 * Save current area as favorite
 */
function saveCurrentArea() {
    const bounds = map.getBounds();
    const center = map.getCenter();
    const zoom = map.getZoom();
    
    const areaData = {
        id: Date.now(),
        name: `منطقة ${new Date().toLocaleDateString('ar-IQ')}`,
        center: { lat: center.lat, lng: center.lng },
        bounds: {
            north: bounds.getNorth(),
            south: bounds.getSouth(),
            east: bounds.getEast(),
            west: bounds.getWest()
        },
        zoom: zoom,
        savedAt: new Date().toISOString()
    };
    
    // Get existing favorites from localStorage
    let favorites = JSON.parse(localStorage.getItem('favoriteAreas') || '[]');
    favorites.push(areaData);
    localStorage.setItem('favoriteAreas', JSON.stringify(favorites));
    
    // Refresh the list
    loadFavoriteAreas();
    
    showNotification('تم حفظ المنطقة بنجاح', 'success');
}

/**
 * Load favorite areas
 */
function loadFavoriteAreas() {
    const favorites = JSON.parse(localStorage.getItem('favoriteAreas') || '[]');
    const listContainer = document.getElementById('favorite-areas-list');
    
    if (favorites.length === 0) {
        listContainer.innerHTML = '<p style="color: var(--text-secondary, rgba(255, 255, 255, 0.7)); font-size: 0.9rem;">لا توجد مناطق محفوظة</p>';
        return;
    }
    
    listContainer.innerHTML = '';
    
    favorites.forEach(area => {
        const item = document.createElement('div');
        item.className = 'favorite-area-item';
        item.innerHTML = `
            <div class="favorite-area-name">${area.name}</div>
            <div class="favorite-area-actions">
                <button class="btn-icon" onclick="goToFavoriteArea(${area.id})" title="الذهاب إلى المنطقة">📍</button>
                <button class="btn-icon" onclick="deleteFavoriteArea(${area.id})" title="حذف">🗑️</button>
            </div>
        `;
        listContainer.appendChild(item);
    });
}

/**
 * Go to favorite area
 */
window.goToFavoriteArea = function(areaId) {
    const favorites = JSON.parse(localStorage.getItem('favoriteAreas') || '[]');
    const area = favorites.find(f => f.id === areaId);
    
    if (area) {
        const bounds = L.latLngBounds([
            [area.bounds.south, area.bounds.west],
            [area.bounds.north, area.bounds.east]
        ]);
        
        map.fitBounds(bounds);
        showNotification('تم الانتقال إلى المنطقة المحفوظة', 'success');
    }
}

/**
 * Delete favorite area
 */
window.deleteFavoriteArea = function(areaId) {
    let favorites = JSON.parse(localStorage.getItem('favoriteAreas') || '[]');
    favorites = favorites.filter(f => f.id !== areaId);
    localStorage.setItem('favoriteAreas', JSON.stringify(favorites));
    
    loadFavoriteAreas();
    showNotification('تم حذف المنطقة', 'success');
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideDown {
        from { transform: translateX(-50%) translateY(-100%); opacity: 0; }
        to { transform: translateX(-50%) translateY(0); opacity: 1; }
    }
    @keyframes slideUp {
        from { transform: translateX(-50%) translateY(0); opacity: 1; }
        to { transform: translateX(-50%) translateY(-100%); opacity: 0; }
    }
`;
document.head.appendChild(style);