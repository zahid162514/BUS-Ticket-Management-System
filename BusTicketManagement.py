import json
import os
from bus import BUS, ROWS, COLS
from passenger import Passenger

class BusReservationSystem:
    def __init__(self):
        self.buses = []
        self.passengers = []
        self.data_file = "bus_data.txt"
        self.booking_history_file = "booking_history.txt"
        self.initialize_buses()
    
    def initialize_buses(self):
        bus1 = BUS("B001", "9:00 AM", "6:00 PM", "Delhi", "Mumbai", 500)
        bus2 = BUS("B002", "2:00 PM", "11:00 PM", "Delhi", "Bangalore", 600)
        bus3 = BUS("B003", "8:00 PM", "6:00 AM", "Mumbai", "Chennai", 700)
        self.buses.extend([bus1, bus2, bus3])

    @staticmethod
    def format_seat(row, col):
        return f"{chr(65 + row)}{col + 1}"

    def get_bus_by_id(self, bus_id):
        for bus in self.buses:
            if bus.get_bus_id().lower() == bus_id.lower():
                return bus
        return None

    def get_bus_by_destination(self, destination):
        for bus in self.buses:
            if bus.get_destination().lower() == destination.lower():
                return bus
        return None

    def get_available_destinations(self):
        destinations = []
        for bus in self.buses:
            destination = bus.get_destination()
            if destination not in destinations:
                destinations.append(destination)
        return destinations

    def get_bus_summaries(self):
        summaries = []
        for bus in self.buses:
            summaries.append(
                {
                    "bus_id": bus.get_bus_id(),
                    "arrival": bus.get_arrival(),
                    "departure": bus.get_departure(),
                    "source": bus.get_source(),
                    "destination": bus.get_destination(),
                    "route": f"{bus.get_source()} -> {bus.get_destination()}",
                    "fare": bus.fare,
                    "available_seats": bus.get_available_seat_count(),
                    "booked_seats": len(bus.get_booked_seats()),
                }
            )
        return summaries

    def get_booking_summary(self):
        bookings = []
        for passenger in self.passengers:
            bus = self.get_bus_by_id(passenger.get_bus_assigned() or "")
            if not bus:
                continue

            seat_row = passenger.get_seat_row()
            seat_col = passenger.get_seat_col()
            bookings.append(
                {
                    "name": passenger.get_name(),
                    "phone": passenger.get_phone() or "",
                    "bus_id": bus.get_bus_id(),
                    "route": f"{bus.get_source()} -> {bus.get_destination()}",
                    "source": bus.get_source(),
                    "destination": bus.get_destination(),
                    "arrival": bus.get_arrival(),
                    "departure": bus.get_departure(),
                    "fare": bus.fare,
                    "seat_row": seat_row,
                    "seat_col": seat_col,
                    "seat": self.format_seat(seat_row, seat_col)
                    if seat_row is not None and seat_col is not None
                    else "",
                }
            )
        return bookings

    def find_passenger_by_name(self, name):
        for passenger in self.passengers:
            if passenger.get_name().lower() == name.lower():
                return passenger
        return None

    def find_passenger_by_bus_and_seat(self, bus_id, row, col):
        for passenger in self.passengers:
            if (
                passenger.get_bus_assigned()
                and passenger.get_bus_assigned().lower() == bus_id.lower()
                and passenger.get_seat_row() == row
                and passenger.get_seat_col() == col
            ):
                return passenger
        return None

    def book_ticket_by_details(self, destination, name, phone, row, col):
        if not destination:
            raise ValueError("Destination cannot be empty")
        if not name:
            raise ValueError("Passenger name cannot be empty")
        if not phone:
            raise ValueError("Phone cannot be empty")

        bus = self.get_bus_by_destination(destination)
        if not bus:
            raise ValueError(f"No bus found for destination: {destination}")

        if row is None or col is None:
            raise ValueError("Seat selection is required")
        if row < 0 or row >= ROWS or col < 0 or col >= COLS:
            raise ValueError("Seat out of bounds")

        seat_label = self.format_seat(row, col)
        if bus.is_seat_booked(row, col):
            raise ValueError(f"Seat {seat_label} is already booked.")

        if not bus.book_seat(row, col, name, phone):
            raise ValueError(f"Unable to book seat {seat_label}.")

        passenger = Passenger(name, row, col, bus.get_bus_id(), phone)
        self.passengers.append(passenger)
        self.save_booking_history(passenger, bus, "BOOKED")
        return passenger, bus

    def cancel_booking_by_bus_and_seat(self, bus_id, row, col):
        if not bus_id:
            raise ValueError("Bus ID cannot be empty")

        bus = self.get_bus_by_id(bus_id)
        if not bus:
            raise ValueError(f"No bus found with ID: {bus_id}")

        passenger_found = self.find_passenger_by_bus_and_seat(bus_id, row, col)
        if not passenger_found:
            raise ValueError(
                f"No booking found for bus {bus_id} seat {self.format_seat(row, col)}"
            )

        if bus.cancel_seat(row, col):
            self.passengers.remove(passenger_found)
            self.save_booking_history(passenger_found, bus, "CANCELLED")
            return passenger_found, bus

        raise ValueError(
            f"Cancellation failed for seat {self.format_seat(row, col)} on bus {bus_id}"
        )

    def cancel_ticket_by_name(self, name):
        if not name:
            raise ValueError("Name cannot be empty")

        passenger_found = self.find_passenger_by_name(name)
        if not passenger_found:
            raise ValueError(f"No booking found for: {name}")

        seat_row = passenger_found.get_seat_row()
        seat_col = passenger_found.get_seat_col()
        if seat_row is None or seat_col is None:
            raise ValueError(f"No active booking found for: {name}")

        return self.cancel_booking_by_bus_and_seat(
            passenger_found.get_bus_assigned(), seat_row, seat_col
        )
    
    def display_menu(self):
        print("==========================================")
        print("WELCOME TO BUS RESERVATION SYSTEM")
        print("==========================================")
        print("1. Display All Bus Details")
        print("2. Check Seat Availability")
        print("3. Book Ticket")
        print("4. Cancel Ticket")
        print("5. Save Data to File")
        print("6. Load Data from File")
        print("7. Exit")
        print("Enter your choice (1-7):")
    
    def display_all_bus_details(self):
        if not self.buses:
            print("No buses available.")
            return
        
        print("\n=== ALL BUS DETAILS ===")
        for bus in self.buses:
            bus.display_bus_details()
            print(f"Available Seats: {bus.get_available_seat_count()}/16")
    
    def check_seat_availability(self):
        try:
            destination = input("Enter destination: ").strip()
            if not destination:
                raise ValueError("Destination cannot be empty")
            
            found = False
            for bus in self.buses:
                if bus.get_destination().lower() == destination.lower():
                    found = True
                    print(f"\nBus {bus.get_bus_id()} to {destination}:")
                    bus.display_available_seats()
            
            if not found:
                print(f"No buses found for destination: {destination}")
                
        except ValueError as e:
            print(f"Error: {e}")
    
    def book_ticket(self):
        try:
            destination = input("Enter destination: ").strip()
            if not destination:
                raise ValueError("Destination cannot be empty")
            selected_bus = self.get_bus_by_destination(destination)
            if not selected_bus:
                raise ValueError(f"No bus found for destination: {destination}")

            print(f"\nBus found: {selected_bus.get_bus_id()}")
            selected_bus.display_available_seats()
            
            while True:
                name = input("Enter passenger name: ").strip()
                if name:
                    break
                print("Name cannot be empty.")
            
            while True:
                phone = input("Enter phone number: ").strip()
                if phone:
                    break
                print("Phone cannot be empty.")
            
            while True:
                try:
                    row_input = input("Enter row (A, B, C, D): ").strip().upper()
                    if row_input not in ['A', 'B', 'C', 'D']:
                        raise ValueError("Invalid row")
                    
                    col_input = input("Enter column (1, 2, 3, 4): ").strip()
                    if col_input not in ['1', '2', '3', '4']:
                        raise ValueError("Invalid column")
                    
                    row = ord(row_input) - ord('A')
                    col = int(col_input) - 1
                    
                    if row < 0 or row >= ROWS or col < 0 or col >= COLS:
                        raise ValueError("Seat out of bounds")
                    
                    break
                    
                except ValueError as e:
                    print(f"Error: {e}. Try again.")
            
            passenger, selected_bus = self.book_ticket_by_details(
                destination, name, phone, row, col
            )

            print("\n=== TICKET BOOKED SUCCESSFULLY ===")
            print(f"Passenger: {passenger.get_name()}")
            print(f"Bus: {selected_bus.get_bus_id()}")
            print(f"Seat: {row_input}{col_input}")
            print(f"Route: {selected_bus.get_source()} to {selected_bus.get_destination()}")
            print(f"Fare: Rs. {selected_bus.fare}")
                
        except ValueError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")
    
    def cancel_ticket(self):
        try:
            if not self.passengers:
                print("No bookings found.")
                return
            
            name = input("Enter passenger name: ").strip()
            if not name:
                raise ValueError("Name cannot be empty")
            passenger_found, bus_found = self.cancel_ticket_by_name(name)
            print(
                f"Ticket cancelled for {passenger_found.get_name()} "
                f"on bus {bus_found.get_bus_id()} seat {self.format_seat(passenger_found.get_seat_row(), passenger_found.get_seat_col())}"
            )
                
        except ValueError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")
    
    def save_to_file(self):
        try:
            data = {'buses': [], 'passengers': []}
            
            for bus in self.buses:
                bus_data = {
                    'bus_id': bus.get_bus_id(),
                    'arrival': bus.get_arrival(),
                    'departure': bus.get_departure(),
                    'source': bus.get_source(),
                    'destination': bus.get_destination(),
                    'fare': bus.fare,
                    'seats': bus.bus_info['seats'],
                    'booked_seats': bus.get_booked_seats()
                }
                data['buses'].append(bus_data)
            
            for passenger in self.passengers:
                passenger_data = {
                    'name': passenger.get_name(),
                    'seat_row': passenger.get_seat_row(),
                    'seat_col': passenger.get_seat_col(),
                    'bus_assigned': passenger.get_bus_assigned(),
                    'phone': passenger.get_phone()
                }
                data['passengers'].append(passenger_data)
            
            with open(self.data_file, 'w') as file:
                json.dump(data, file, indent=2)
            
            print(f"Data saved to {self.data_file}")
            return True, f"Data saved to {self.data_file}"
            
        except IOError as e:
            print(f"File error: {e}")
            return False, f"File error: {e}"
        except Exception as e:
            print(f"Save error: {e}")
            return False, f"Save error: {e}"
    
    def load_from_file(self):
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as file:
                    data = json.load(file)
                
                self.buses = []
                for bus_data in data.get('buses', []):
                    bus = BUS(
                        bus_data['bus_id'],
                        bus_data['arrival'],
                        bus_data['departure'],
                        bus_data['source'],
                        bus_data['destination'],
                        bus_data['fare']
                    )
                    bus.bus_info['seats'] = bus_data['seats']
                    bus.bus_info['booked_seats'] = bus_data['booked_seats']
                    self.buses.append(bus)
                
                self.passengers = []
                for passenger_data in data.get('passengers', []):
                    passenger = Passenger(
                        passenger_data['name'],
                        passenger_data['seat_row'],
                        passenger_data['seat_col'],
                        passenger_data['bus_assigned'],
                        passenger_data.get('phone')
                    )
                    self.passengers.append(passenger)
                
                print(f"Data loaded from {self.data_file}")
                return True, f"Data loaded from {self.data_file}"
            else:
                print("No data file found")
                return False, "No data file found"
            
        except FileNotFoundError:
            print("Data file not found")
            return False, "Data file not found"
        except IOError as e:
            print(f"File error: {e}")
            return False, f"File error: {e}"
        except json.JSONDecodeError as e:
            print(f"Data file corrupted: {e}")
            return False, f"Data file corrupted: {e}"
        except Exception as e:
            print(f"Load error: {e}")
            return False, f"Load error: {e}"
    
    def save_booking_history(self, passenger, bus, action):
        try:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            history_entry = f"{timestamp} - {action} - {passenger.get_name()}"
            if passenger.get_phone():
                history_entry += f" - Phone: {passenger.get_phone()}"
            history_entry += f" - Bus: {bus.get_bus_id()}"
            if passenger.get_seat_row() is not None:
                seat = self.format_seat(passenger.get_seat_row(), passenger.get_seat_col())
                history_entry += f" - Seat: {seat}"
            history_entry += "\n"
            
            with open(self.booking_history_file, 'a') as file:
                file.write(history_entry)
                
        except IOError as e:
            print(f"History save error: {e}")
    
    def run(self):
        while True:
            try:
                self.display_menu()
                choice = input("Your choice: ").strip()
                
                if choice == '1':
                    self.display_all_bus_details()
                elif choice == '2':
                    self.check_seat_availability()
                elif choice == '3':
                    self.book_ticket()
                elif choice == '4':
                    self.cancel_ticket()
                elif choice == '5':
                    self.save_to_file()
                elif choice == '6':
                    self.load_from_file()
                elif choice == '7':
                    print("Thank you for using Bus Reservation System!")
                    break
                else:
                    raise ValueError("Invalid choice")
                    
            except ValueError as e:
                print(f"Error: {e}")
            except KeyboardInterrupt:
                print("\nProgram interrupted")
                break
            except Exception as e:
                print(f"Unexpected error: {e}")

if __name__ == "__main__":
    system = BusReservationSystem()
    system.run()
