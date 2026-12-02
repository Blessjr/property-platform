document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-property-map]").forEach((container) => {
    const dataElement = document.getElementById(container.dataset.mapDataId);
    const properties = dataElement ? JSON.parse(dataElement.textContent) : [];
    // Default view: Dubai, United Arab Emirates. Fitted to listings when any are present.
    const DEFAULT_CENTER = [25.2048, 55.2708];
    const map = L.map(container).setView(DEFAULT_CENTER, 10);
    const markers = L.featureGroup().addTo(map);
    const mapControls = container.closest("section");
    const locationButton = mapControls?.querySelector("[data-map-use-location]");
    const clearButton = mapControls?.querySelector("[data-map-clear-location]");
    const radiusControl = mapControls?.querySelector("[data-map-radius]");
    const status = mapControls?.querySelector("[data-map-status]");
    const emptyMessage = mapControls?.querySelector("[data-map-no-properties]");
    let approximateLocation = null;
    let locationMarker = null;
    let radiusCircle = null;

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    const priceIcon = (price) => {
      const badge = document.createElement("span");
      badge.className = "property-map__price-marker";
      badge.textContent = price;
      return L.divIcon({
        className: "property-map__price-wrap",
        html: badge,
        iconSize: [112, 30],
        iconAnchor: [56, 30],
      });
    };

    const popupContent = (property) => {
      const popup = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = property.title;
      const location = document.createElement("p");
      location.textContent = property.city;
      const link = document.createElement("a");
      link.href = property.url;
      link.textContent = "View property";
      link.className = "font-semibold text-blue-700 underline";
      popup.append(title, location, link);
      return popup;
    };

    const distanceKm = (first, second) => {
      const radians = (degrees) => (degrees * Math.PI) / 180;
      const latitudeDelta = radians(second.latitude - first.latitude);
      const longitudeDelta = radians(second.longitude - first.longitude);
      const arc =
        Math.sin(latitudeDelta / 2) ** 2 +
        Math.cos(radians(first.latitude)) *
          Math.cos(radians(second.latitude)) *
          Math.sin(longitudeDelta / 2) ** 2;
      return 6371 * 2 * Math.atan2(Math.sqrt(arc), Math.sqrt(1 - arc));
    };

    const updateMap = () => {
      const radius = radiusControl ? Number(radiusControl.value) : null;
      const visibleProperties = properties.filter(
        (property) =>
          !approximateLocation ||
          distanceKm(approximateLocation, property) <= radius
      );
      markers.clearLayers();
      visibleProperties.forEach((property) => {
        L.marker([property.latitude, property.longitude], {
          icon: priceIcon(property.price),
        })
          .bindPopup(popupContent(property))
          .addTo(markers);
      });

      if (radiusCircle && approximateLocation && radius) {
        radiusCircle.setRadius(radius * 1000);
      }

      document.querySelectorAll("[data-property-result]").forEach((card) => {
        if (!approximateLocation) {
          card.hidden = false;
          return;
        }
        const property = properties.find(
          (item) => String(item.id) === card.dataset.propertyResult
        );
        card.hidden =
          !property || distanceKm(approximateLocation, property) > radius;
      });

      if (emptyMessage) {
        emptyMessage.hidden = properties.length > 0;
      }
      if (status) {
        status.textContent = approximateLocation
          ? `Showing ${visibleProperties.length} mapped propert${visibleProperties.length === 1 ? "y" : "ies"} within ${radius} km of your approximate location.`
          : `${properties.length} mapped propert${properties.length === 1 ? "y" : "ies"} in these results. Your device location is optional and is never saved.`;
      }
    };

    if (properties.length === 1) {
      map.setView([properties[0].latitude, properties[0].longitude], 13);
    } else if (properties.length > 1) {
      map.fitBounds(
        L.latLngBounds(properties.map((property) => [property.latitude, property.longitude])),
        { padding: [24, 24], maxZoom: 13 }
      );
    }

    updateMap();

    if (locationButton) {
      locationButton.addEventListener("click", () => {
        if (!navigator.geolocation) {
          status.textContent = "This browser does not support location access.";
          return;
        }
        status.textContent = "Waiting for location permission…";
        navigator.geolocation.getCurrentPosition(
          ({ coords }) => {
            approximateLocation = {
              latitude: Math.round(coords.latitude * 100) / 100,
              longitude: Math.round(coords.longitude * 100) / 100,
            };
            const point = [approximateLocation.latitude, approximateLocation.longitude];
            if (locationMarker) map.removeLayer(locationMarker);
            if (radiusCircle) map.removeLayer(radiusCircle);
            locationMarker = L.circleMarker(point, {
              radius: 7,
              color: "#1d4ed8",
              fillColor: "#3b82f6",
              fillOpacity: 0.9,
            })
              .bindPopup("Your approximate location")
              .addTo(map);
            radiusCircle = L.circle(point, {
              radius: Number(radiusControl.value) * 1000,
              color: "#1d4ed8",
              fillColor: "#3b82f6",
              fillOpacity: 0.08,
              weight: 1,
            }).addTo(map);
            map.setView(point, 11);
            updateMap();
          },
          (error) => {
            const errors = {
              1: "Location permission was denied. You can still browse all listings.",
              2: "Your location could not be determined. You can still browse all listings.",
              3: "Location lookup timed out. Please try again.",
            };
            status.textContent = errors[error.code] || "Location lookup failed.";
          },
          { enableHighAccuracy: false, maximumAge: 60000, timeout: 10000 }
        );
      });
    }

    clearButton?.addEventListener("click", () => {
      approximateLocation = null;
      if (locationMarker) map.removeLayer(locationMarker);
      if (radiusCircle) map.removeLayer(radiusCircle);
      locationMarker = null;
      radiusCircle = null;
      if (properties.length > 1) {
        map.fitBounds(
          L.latLngBounds(properties.map((property) => [property.latitude, property.longitude])),
          { padding: [24, 24], maxZoom: 13 }
        );
      } else if (properties.length === 1) {
        map.setView([properties[0].latitude, properties[0].longitude], 13);
      } else {
        map.setView(DEFAULT_CENTER, 10);
      }
      updateMap();
    });

    radiusControl?.addEventListener("change", updateMap);

    const picker = container.matches("[data-property-pin-picker]");
    if (picker) {
      const latitudeField = document.getElementById(container.dataset.latitudeInput);
      const longitudeField = document.getElementById(container.dataset.longitudeInput);
      let pin = null;
      const setPin = (latitude, longitude) => {
        latitudeField.value = latitude.toFixed(6);
        longitudeField.value = longitude.toFixed(6);
        if (pin) {
          pin.setLatLng([latitude, longitude]);
          return;
        }
        pin = L.marker([latitude, longitude], { draggable: true }).addTo(map);
        pin.on("dragend", () => {
          const position = pin.getLatLng();
          latitudeField.value = position.lat.toFixed(6);
          longitudeField.value = position.lng.toFixed(6);
        });
      };
      const existingLatitude = Number(latitudeField.value);
      const existingLongitude = Number(longitudeField.value);
      if (latitudeField.value && longitudeField.value) {
        setPin(existingLatitude, existingLongitude);
        map.setView([existingLatitude, existingLongitude], 14);
      }
      map.on("click", (event) => setPin(event.latlng.lat, event.latlng.lng));
      container.closest("section")?.querySelector("[data-map-clear-pin]")?.addEventListener("click", () => {
        if (pin) map.removeLayer(pin);
        pin = null;
        latitudeField.value = "";
        longitudeField.value = "";
      });
    }

    window.setTimeout(() => map.invalidateSize(), 0);
  });
});
