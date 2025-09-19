#!/usr/bin/env python3
"""
Script to delete stop IDs from 212 to 320 and their related data from GTFS files.
This script will:
1. Delete stops from stops.txt
2. Delete related stop_times from stop_times.txt
3. Delete trips that reference these stops from trips.txt
4. Delete routes that are no longer referenced from routes.txt
5. Delete shapes that are no longer referenced from shapes.txt
"""

import csv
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

def save_csv_file(filepath, data, fieldnames):
    """Save data to a CSV file."""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

def delete_stops_and_related_data():
    """Main function to delete stop IDs 212-320 and related data."""
    
    # Define the range of stop IDs to delete
    stop_ids_to_delete = set(str(i) for i in range(212, 321))  # 212 to 320 inclusive
    
    print(f"Deleting stop IDs: {sorted(stop_ids_to_delete)}")
    
    # 1. Load and process stops.txt
    print("Processing stops.txt...")
    stops_data = load_csv_file('stops.txt')
    original_stops_count = len(stops_data)
    
    # Filter out stops with IDs in the deletion range
    filtered_stops = [row for row in stops_data if row['stop_id'] not in stop_ids_to_delete]
    deleted_stops_count = original_stops_count - len(filtered_stops)
    
    print(f"Deleted {deleted_stops_count} stops from stops.txt")
    
    # Save filtered stops
    if filtered_stops:
        save_csv_file('stops.txt', filtered_stops, stops_data[0].keys())
    
    # 2. Load and process stop_times.txt
    print("Processing stop_times.txt...")
    stop_times_data = load_csv_file('stop_times.txt')
    original_stop_times_count = len(stop_times_data)
    
    # Find trips that reference deleted stops
    trips_to_delete = set()
    filtered_stop_times = []
    
    for row in stop_times_data:
        if row['stop_id'] in stop_ids_to_delete:
            trips_to_delete.add(row['trip_id'])
        else:
            filtered_stop_times.append(row)
    
    deleted_stop_times_count = original_stop_times_count - len(filtered_stop_times)
    print(f"Deleted {deleted_stop_times_count} stop_times from stop_times.txt")
    print(f"Found {len(trips_to_delete)} trips to delete")
    
    # Save filtered stop_times
    if filtered_stop_times:
        save_csv_file('stop_times.txt', filtered_stop_times, stop_times_data[0].keys())
    
    # 3. Load and process trips.txt
    print("Processing trips.txt...")
    trips_data = load_csv_file('trips.txt')
    original_trips_count = len(trips_data)
    
    # Filter out trips that reference deleted stops
    filtered_trips = [row for row in trips_data if row['trip_id'] not in trips_to_delete]
    deleted_trips_count = original_trips_count - len(filtered_trips)
    
    print(f"Deleted {deleted_trips_count} trips from trips.txt")
    
    # Find routes that are no longer referenced
    remaining_routes = set()
    for row in filtered_trips:
        remaining_routes.add(row['route_id'])
    
    # Save filtered trips
    if filtered_trips:
        save_csv_file('trips.txt', filtered_trips, trips_data[0].keys())
    
    # 4. Load and process routes.txt
    print("Processing routes.txt...")
    routes_data = load_csv_file('routes.txt')
    original_routes_count = len(routes_data)
    
    # Filter out routes that are no longer referenced
    filtered_routes = [row for row in routes_data if row['route_id'] in remaining_routes]
    deleted_routes_count = original_routes_count - len(filtered_routes)
    
    print(f"Deleted {deleted_routes_count} routes from routes.txt")
    
    # Save filtered routes
    if filtered_routes:
        save_csv_file('routes.txt', filtered_routes, routes_data[0].keys())
    
    # 5. Load and process shapes.txt
    print("Processing shapes.txt...")
    shapes_data = load_csv_file('shapes.txt')
    original_shapes_count = len(shapes_data)
    
    # Find shapes that are still referenced by remaining trips
    remaining_shapes = set()
    for row in filtered_trips:
        if 'shape_id' in row and row['shape_id']:
            remaining_shapes.add(row['shape_id'])
    
    # Filter out shapes that are no longer referenced
    filtered_shapes = [row for row in shapes_data if row['shape_id'] in remaining_shapes]
    deleted_shapes_count = original_shapes_count - len(filtered_shapes)
    
    print(f"Deleted {deleted_shapes_count} shapes from shapes.txt")
    
    # Save filtered shapes
    if filtered_shapes:
        save_csv_file('shapes.txt', filtered_shapes, shapes_data[0].keys())
    
    # Summary
    print("\n" + "="*50)
    print("DELETION SUMMARY")
    print("="*50)
    print(f"Stops deleted: {deleted_stops_count}")
    print(f"Stop times deleted: {deleted_stop_times_count}")
    print(f"Trips deleted: {deleted_trips_count}")
    print(f"Routes deleted: {deleted_routes_count}")
    print(f"Shapes deleted: {deleted_shapes_count}")
    print("="*50)
    
    # Verify the deletion
    print("\nVerifying deletion...")
    remaining_stops = load_csv_file('stops.txt')
    remaining_stop_ids = {row['stop_id'] for row in remaining_stops}
    
    # Check if any deleted stop IDs still exist
    still_exist = stop_ids_to_delete.intersection(remaining_stop_ids)
    if still_exist:
        print(f"WARNING: Some stop IDs still exist: {sorted(still_exist)}")
    else:
        print("✓ All stop IDs 212-320 have been successfully deleted")
    
    print(f"Remaining stops: {len(remaining_stops)}")

if __name__ == "__main__":
    # Check if we're in the right directory
    required_files = ['stops.txt', 'stop_times.txt', 'trips.txt', 'routes.txt', 'shapes.txt']
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print(f"Error: Missing required files: {missing_files}")
        print("Please run this script in the directory containing the GTFS files.")
        exit(1)
    
    # Create backup of original files
    print("Creating backup of original files...")
    backup_dir = "backup_original"
    os.makedirs(backup_dir, exist_ok=True)
    
    for file in required_files:
        import shutil
        shutil.copy2(file, os.path.join(backup_dir, file))
    
    print(f"Backup created in '{backup_dir}' directory")
    
    # Confirm deletion
    response = input(f"\nAre you sure you want to delete stop IDs 212-320 and all related data? (yes/no): ")
    if response.lower() not in ['yes', 'y']:
        print("Operation cancelled.")
        exit(0)
    
    # Perform the deletion
    delete_stops_and_related_data()
    
    print("\nDeletion completed successfully!")
    print("Original files have been backed up in the 'backup_original' directory.")