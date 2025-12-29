current_occupancy = 0

def update_occupancy(count):
    global current_occupancy
    current_occupancy = count

def get_occupancy():
    return current_occupancy
