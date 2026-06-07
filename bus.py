import json
import os
from datetime import datetime

ROWS = 4
COLS = 4

class BUS:
    def __init__(self, bus_id, arrival, departure, source, destination, fare):
        self.bus_info = {
            'bus_id': bus_id,
            'arrival': arrival,
            'departure': departure,
            'source': source,
            'destination': destination,
            'seats': [[False for _ in range(COLS)] for _ in range(ROWS)],
            'booked_seats': []
        }
        self.fare = fare
    
    def get_bus_id(self):
        return self.bus_info['bus_id']
    
    def set_bus_id(self, bus_id):
        self.bus_info['bus_id'] = bus_id
    
    def get_arrival(self):
        return self.bus_info['arrival']
    
    def set_arrival(self, arrival):
        self.bus_info['arrival'] = arrival
    
    def get_departure(self):
        return self.bus_info['departure']
    
    def set_departure(self, departure):
        self.bus_info['departure'] = departure
    
    def get_source(self):
        return self.bus_info['source']
    
    def set_source(self, source):
        self.bus_info['source'] = source
    
    def get_destination(self):
        return self.bus_info['destination']
    
    def set_destination(self, destination):
        self.bus_info['destination'] = destination

    def is_seat_booked(self, row, col):
        if 0 <= row < ROWS and 0 <= col < COLS:
            return self.bus_info['seats'][row][col]
        return False

    def get_booked_seats(self):
        return list(self.bus_info['booked_seats'])
    
    def display_bus_details(self):
        print(f"Bus ID: {self.bus_info['bus_id']}")
        print(f"Arrival: {self.bus_info['arrival']}")
        print(f"Departure: {self.bus_info['departure']}")
        print(f"Source: {self.bus_info['source']}")
        print(f"Destination: {self.bus_info['destination']}")
        print(f"Fare: Rs. {self.fare}")
        print("-" * 40)
    
    def display_available_seats(self):
        print("\nSeat Layout (X = Booked, O = Available):")
        print("    1   2   3   4")
        
        for row in range(ROWS):
            row_label = chr(65 + row)
            row_display = f"{row_label}   "
            
            for col in range(COLS):
                if self.bus_info['seats'][row][col]:
                    row_display += "X   "
                else:
                    row_display += "O   "
            
            print(row_display)
    
    def book_seat(self, row, col, name, phone):
        if 0 <= row < ROWS and 0 <= col < COLS:
            if not self.bus_info['seats'][row][col]:
                self.bus_info['seats'][row][col] = True
                
                seat_info = {
                    'row': row,
                    'col': col,
                    'name': name,
                    'phone': phone,
                    'booking_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                self.bus_info['booked_seats'].append(seat_info)
                return True
            else:
                print(f"Seat {chr(65 + row)}{col + 1} is already booked.")
        return False
    
    def cancel_seat(self, row, col):
        if 0 <= row < ROWS and 0 <= col < COLS:
            if self.bus_info['seats'][row][col]:
                self.bus_info['seats'][row][col] = False
                
                self.bus_info['booked_seats'] = [
                    seat for seat in self.bus_info['booked_seats'] 
                    if not (seat['row'] == row and seat['col'] == col)
                ]
                return True
        return False
    
    def get_available_seat_count(self):
        count = 0
        for row in range(ROWS):
            for col in range(COLS):
                if not self.bus_info['seats'][row][col]:
                    count += 1
        return count
