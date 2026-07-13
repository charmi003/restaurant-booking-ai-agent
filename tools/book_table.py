import csv
from datetime import datetime

def book_table(table_name: str, time: str, reservation_name: str) -> str:
    ## CONVERT TIME TO DATETIME OBJECT
    input_time = datetime.strptime(time,"%H:%M")

    ## READ THE CSV
    with open("data/bookings.csv", "r") as file:
        reader = csv.DictReader(file)
        bookings = list(reader)

    ## FIND THE CORRECT ROW AND CHECK IF THE SLOT IS STILL AVAILABLE
    for booking in bookings:
        booking_time = datetime.strptime(booking["time"], "%H:%M")
        if booking_time == input_time and table_name in booking:
            if booking[table_name] == "":
                ## THE SLOT IS AVAILABLE, UPDATE IT
                booking[table_name] = reservation_name

                ## WRITE THE UPDATED CSV BACK
                with open("data/bookings.csv", "w", newline="") as file:
                    fieldnames = reader.fieldnames
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(bookings)

                return (
                    f"✅ Booking Success: {table_name} at {time} for {reservation_name}"
                )
            else:
                return (
                    f"❌ Booking Failed: {table_name} at {time} is already booked"
                )
    
    return (
        f"❌ Booking Failed: {table_name} at {time} not found!"
    )