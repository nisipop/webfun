# UFO Sightings Explorer — Technical Specification

## Project Goal

Build a **static interactive web page** that visualizes UFO sightings from the **EuroUFO Index dataset**.

The purpose is to explore the dataset visually and reveal patterns such as:

* geographic hotspots
* busiest countries
* sightings over time
* recurring locations

The project should be implemented using:

* **Vanilla JavaScript**
* **HTML**
* **CSS**

No frontend framework should be used.

External libraries are allowed if lightweight and focused (e.g. Leaflet for maps).

---

# Dataset

Source:

https://www.euroufo.net/euroufo-index/

The dataset will be **downloaded and converted to JSON locally**.

Expected dataset size:

* ~3000–5000 records
* JSON size ~1–2 MB

This dataset can be safely loaded directly in the browser.

---

# Data Format

Create a JSON dataset optimized for visualization.

Example schema:

```json
[
  {
    "id": "EU1234",
    "date": "2021-07-11",
    "year": 2021,
    "month": 7,
    "country": "Germany",
    "city": "Munich",
    "lat": 48.1351,
    "lon": 11.5820,
    "source": "CENAP",
    "shape": "triangle",
    "description": "Triangular object seen moving silently",
    "url": "https://www.euroufo.net/case/1234"
  }
]
```

Derived fields such as `year` and `month` should be included to make filtering faster.

Dataset file:

```
/data/ufo_sightings.json
```

---

# Core Features

## 1. Interactive Map (Primary Visualization)

The main visualization will be a **map of Europe showing UFO sightings**.

Each sighting is represented by a point on the map.

### Required functionality

* markers for each sighting
* marker clustering when zoomed out
* zoomable map
* hover tooltip
* click to open event details

### Marker Tooltip

Display:

* date
* location
* country
* source

### Marker Click

Open a **detail panel** showing:

* date
* location
* country
* description
* source
* link to original report

---

## 2. Hotspot Visualization

Show areas with the **highest density of sightings**.

Possible approaches:

* heatmap layer
* cluster size highlighting

Display also a list:

```
Top UFO Hotspots
1. Netherlands
2. Germany
3. United Kingdom
4. France
5. Italy
```

---

## 3. Timeline Visualization

Display sightings over time.

Chart showing:

* sightings per year

Possible chart:

```
Year → Number of sightings
```

User should be able to filter sightings by:

* year range

Example UI:

```
[ 1990 ----------- 2024 ]
```

Filtering the timeline should update the map.

---

## 4. Country Statistics

Show which countries have the most sightings.

Display as:

* bar chart

Example:

```
Netherlands   ██████████
Germany       ████████
UK            ██████
France        █████
Italy         ███
```

Clicking a country should filter the map.

---

# UI Layout

Page layout structure:

```
------------------------------------------------
HEADER

UFO Sightings Explorer

------------------------------------------------

FILTER BAR
Year range | Country filter | Reset filters

------------------------------------------------

MAIN CONTENT

MAP (70%)              SIDEBAR (30%)

                       Timeline chart
                       Country statistics
                       Hotspot list

------------------------------------------------

DETAIL PANEL (modal)
```

---

# Map Library

Use **Leaflet.js**.

Required features:

* tile map
* marker layers
* clustering plugin

Recommended plugins:

* Leaflet.markercluster
* Leaflet.heat (optional)

---

# Charts

Use **Chart.js** for simple charts.

Required charts:

* sightings per year
* sightings per country

Charts should update dynamically when filters change.

---

# Filters

Filters should apply to:

* map markers
* charts
* hotspot list

Filters to implement:

* year range
* country
* data source (optional)

Reset button should restore default view.

---

# Performance

Dataset size is small (<5k records).

Optimization strategies:

* load dataset once
* keep dataset in memory
* filter using JavaScript arrays

Avoid unnecessary DOM updates.

---

# File Structure

Recommended project structure:

```
/ufo-explorer

index.html
styles.css
app.js

/data
ufo_sightings.json

/lib
leaflet.js
leaflet.css
chart.js
```

---

# Implementation Plan

Step 1
Load JSON dataset.

Step 2
Initialize Leaflet map.

Step 3
Render markers for sightings.

Step 4
Add clustering.

Step 5
Implement marker popup.

Step 6
Add timeline chart.

Step 7
Add country statistics chart.

Step 8
Implement filtering logic.

Step 9
Add heatmap or hotspot visualization.

---

# Visual Design

Suggested theme:

Dark UI inspired by space / astronomy.

Colors:

```
background: #0b0e17
panel: #111426
highlight: #00e0ff
marker: #ffd166
heatmap: orange/red
```

Font suggestions:

* Inter
* Space Grotesk

Map markers should be bright and visible on dark background.

---

# Future Enhancements (Optional)

Possible future features:

### Animated Sightings Playback

Show sightings appearing over time on the map.

---

### Pattern Analysis

Display insights such as:

* seasonal patterns
* most active decades
* urban vs rural sightings

---

### Shape Categories

If data includes shape:

```
triangle
sphere
disk
light
unknown
```

Add shape filters.

---

### Advanced Clustering

Detect clusters of sightings using spatial clustering algorithms.

---

# Non-Goals

The project does NOT require:

* backend server
* database
* authentication
* real-time updates

This should remain a **static frontend project**.

---

# Success Criteria

The project is successful if a user can:

1. Open the page and see UFO sightings across Europe
2. Identify hotspots visually
3. Explore sightings over time
4. Click a sighting and read the report
5. Filter the dataset interactively
