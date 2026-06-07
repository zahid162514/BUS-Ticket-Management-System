class Passenger:
    def __init__(self, name, seat_row=None, seat_col=None, bus_assigned=None, phone=None):
        self.name = name
        self.seat_row = seat_row
        self.seat_col = seat_col
        self.bus_assigned = bus_assigned
        self.phone = phone
    
    def get_name(self):
        return self.name
    
    def set_name(self, name):
        self.name = name
    
    def get_seat_row(self):
        return self.seat_row
    
    def set_seat_row(self, seat_row):
        self.seat_row = seat_row
    
    def get_seat_col(self):
        return self.seat_col
    
    def set_seat_col(self, seat_col):
        self.seat_col = seat_col
    
    def get_bus_assigned(self):
        return self.bus_assigned
    
    def set_bus_assigned(self, bus_assigned):
        self.bus_assigned = bus_assigned

    def get_phone(self):
        return self.phone

    def set_phone(self, phone):
        self.phone = phone
    
    def book_ticket(self, bus, row, col):
        if bus.book_seat(row, col, self.name, self.phone or ""):
            self.seat_row = row
            self.seat_col = col
            self.bus_assigned = bus.get_bus_id()
            return True
        return False
    
    def cancel_booking(self, bus):
        if self.seat_row is not None and self.seat_col is not None:
            if bus.cancel_seat(self.seat_row, self.seat_col):
                self.seat_row = None
                self.seat_col = None
                self.bus_assigned = None
                return True
        return False
    
    def display_passenger_info(self):
        print(f"Passenger: {self.name}")
        if self.phone:
            print(f"Phone: {self.phone}")
        if self.bus_assigned and self.seat_row is not None and self.seat_col is not None:
            print(f"Bus: {self.bus_assigned}")
            print(f"Seat: {chr(65 + self.seat_row)}{self.seat_col + 1}")
        else:
            print("No active booking")
