#!/usr/bin/env python3
"""
Script to regenerate shapes.geo.json and stops.geo.json from the updated GTFS data.
This script will:
1. Read the updated stops.txt and create stops.geo.json
2. Read the updated shapes.txt and create shapes.geo.json
"""

import csv
import json
import os
from collections import defaultdict

def load_csv_file(filepath):
    """Load a CSV file and return the data as a list of dictionaries."""
    data = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    return data

def create_stops_geojson(stops_data):
    """Create stops.geo.json from stops.txt data."""
    features = []
    
    for stop in stops_data:
        # Skip empty rows
        if not stop.get('stop_id') or not stop.get('stop_lat') or not stop.get('stop_lon'):
            continue
            
        try:
            lat = float(stop['stop_lat'])
            lon = float(stop['stop_lon'])
            
            feature = {
                "type": "Feature",
                "properties": {
                    "stop_id": stop['stop_id'],
                    "name": stop.get('stop_name', ''),
                    "zone_id": stop.get('zone_id', ''),
                    "wheelchair_boarding": stop.get('wheelchair_boarding', '')
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon, lat]  # GeoJSON uses [longitude, latitude]
                }
            }
            features.append(feature)
        except (ValueError, KeyError) as e:
            print(f"Warning: Skipping invalid stop data: {stop.get('stop_id', 'unknown')} - {e}")
            continue
    
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }
    
    return geojson

def create_shapes_geojson(shapes_data):
    """Create shapes.geo.json from shapes.txt data."""
    # Group shape points by shape_id
    shapes = defaultdict(list)
    
    for shape_point in shapes_data:
        # Skip empty rows
        if not shape_point.get('shape_id') or not shape_point.get('shape_pt_lat') or not shape_point.get('shape_pt_lon'):
            continue
            
        try:
            shape_id = shape_point['shape_id']
            lat = float(shape_point['shape_pt_lat'])
            lon = float(shape_point['shape_pt_lon'])
            sequence = int(shape_point['shape_pt_sequence'])
            
            shapes[shape_id].append({
                'lat': lat,
                'lon': lon,
                'sequence': sequence
            })
        except (ValueError, KeyError) as e:
            print(f"Warning: Skipping invalid shape point: {shape_point.get('shape_id', 'unknown')} - {e}")
            continue
    
    features = []
    
    for shape_id, points in shapes.items():
        # Sort points by sequence
        points.sort(key=lambda x: x['sequence'])
        
        # Create coordinate array
        coordinates = [[point['lon'], point['lat']] for point in points]
        
        # Create LineString feature
        feature = {
            "type": "Feature",
            "properties": {
                "shape_id": shape_id
            },
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates
            }
        }
        features.append(feature)
    
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }
    
    return geojson

def main():
    """Main function to regenerate the GeoJSON files."""
    
    print("Regenerating GeoJSON files from updated GTFS data...")
    
    # Check if required files exist
    required_files = ['stops.txt', 'shapes.txt']
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print(f"Error: Missing required files: {missing_files}")
        print("Please run this script in the directory containing the GTFS files.")
        return
    
    # 1. Create stops.geo.json
    print("Processing stops.txt...")
    stops_data = load_csv_file('stops.txt')
    print(f"Loaded {len(stops_data)} stops")
    
    stops_geojson = create_stops_geojson(stops_data)
    
    # Save stops.geo.json
    with open('stops.geo.json', 'w', encoding='utf-8') as f:
        json.dump(stops_geojson, f, ensure_ascii=False, indent=2)
    
    print(f"Created stops.geo.json with {len(stops_geojson['features'])} features")
    
    # 2. Create shapes.geo.json
    print("Processing shapes.txt...")
    shapes_data = load_csv_file('shapes.txt')
    print(f"Loaded {len(shapes_data)} shape points")
    
    shapes_geojson = create_shapes_geojson(shapes_data)
    
    # Save shapes.geo.json
    with open('shapes.geo.json', 'w', encoding='utf-8') as f:
        json.dump(shapes_geojson, f, ensure_ascii=False, indent=2)
    
    print(f"Created shapes.geo.json with {len(shapes_geojson['features'])} features")
    
    # Summary
    print("\n" + "="*50)
    print("GEOJSON REGENERATION SUMMARY")
    print("="*50)
    print(f"Stops processed: {len(stops_data)}")
    print(f"Stops in GeoJSON: {len(stops_geojson['features'])}")
    print(f"Shape points processed: {len(shapes_data)}")
    print(f"Shapes in GeoJSON: {len(shapes_geojson['features'])}")
    print("="*50)
    
    # Verify no deleted stop IDs are present
    print("\nVerifying deletion...")
    deleted_stop_ids = set(str(i) for i in range(212, 321))  # 212 to 320 inclusive
    
    remaining_stop_ids = set()
    for feature in stops_geojson['features']:
        remaining_stop_ids.add(feature['properties']['stop_id'])
    
    still_exist = deleted_stop_ids.intersection(remaining_stop_ids)
    if still_exist:
        print(f"WARNING: Some deleted stop IDs still exist in stops.geo.json: {sorted(still_exist)}")
    else:
        print("✓ All stop IDs 212-320 have been successfully removed from stops.geo.json")
    
    print("\nGeoJSON files regenerated successfully!")

if __name__ == "__main__":
    main()