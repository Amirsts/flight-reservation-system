"""Hand-written SQL equivalents of Q1–Q15, used to check the ORM results."""

TICKET_FLIGHT = "Ticket T JOIN Flight F ON F.FlightID = T.FlightID AND F.AircraftID = T.AircraftID"
CUSTOMER_PAYMENT = ("SELECT B.CustomerID FROM Booking B JOIN Payment P ON P.BookingID = B.BookingID "
                    "JOIN {sub} S ON S.PaymentID = P.PaymentID WHERE B.CustomerID = C.CustomerID")
ONLINE = CUSTOMER_PAYMENT.format(sub="OnlinePayment")
CASH = CUSTOMER_PAYMENT.format(sub="CashPayment")

SQL = {
    1: f"""SELECT DISTINCT C.CustomerID, C.FirstName, C.LastName, C.Email, B.BookingDate, F.FlightNumber
FROM {TICKET_FLIGHT}
JOIN Booking B ON B.BookingID = T.BookingID
JOIN Customer C ON C.CustomerID = B.CustomerID
JOIN Airport A ON A.AirportID = F.ArrivalAirportID
WHERE A.City = 'Tehran'""",
    2: f"""SELECT DISTINCT P.PassengerID, P.FirstName, P.LastName, F.FlightNumber, AL.Name, D.City, A.City
FROM {TICKET_FLIGHT}
JOIN Passenger P ON P.PassengerID = T.PassengerID
JOIN Aircraft AC ON AC.AircraftID = F.AircraftID
JOIN Airline AL ON AL.AirlineID = AC.AirlineID
JOIN Airport D ON D.AirportID = F.DepartureAirportID
JOIN Airport A ON A.AirportID = F.ArrivalAirportID
WHERE D.Country <> A.Country""",
    3: """SELECT DISTINCT F.FlightID, F.FlightNumber, F.DepartureTime, F.ArrivalTime, AC.Model, AL.Name, D.City
FROM Flight F
JOIN Aircraft AC ON AC.AircraftID = F.AircraftID
JOIN Airline AL ON AL.AirlineID = AC.AirlineID
JOIN Airport D ON D.AirportID = F.DepartureAirportID
WHERE AL.Code = %(airline_code)s AND D.City = %(origin_city)s""",
    4: """SELECT DISTINCT C.CustomerID, C.FirstName, C.LastName, B.BookingID, B.BookingDate,
       P.PaymentID, P.Amount, P.PaymentDate, O.GatewayName, O.TransactionRef
FROM Customer C
JOIN Booking B ON B.CustomerID = C.CustomerID
JOIN Payment P ON P.BookingID = B.BookingID
JOIN OnlinePayment O ON O.PaymentID = P.PaymentID""",
    5: """SELECT DISTINCT PS.PassengerID, PS.FirstName, PS.LastName, T.TicketID, B.BookingID, B.BookingDate,
       P.Amount, P.PaymentDate, C.ReceiptNumber, C.AgencyName
FROM Passenger PS
JOIN Ticket T ON T.PassengerID = PS.PassengerID
JOIN Booking B ON B.BookingID = T.BookingID
JOIN Payment P ON P.BookingID = B.BookingID
JOIN CashPayment C ON C.PaymentID = P.PaymentID""",
    6: f"""SELECT C.CustomerID, C.FirstName, C.LastName FROM Customer C
WHERE EXISTS ({ONLINE}) AND NOT EXISTS ({CASH})""",
    7: """SELECT DISTINCT F1.FlightNumber, F2.FlightNumber, AC.Model, AL.Name
FROM Flight F1
JOIN Flight F2 ON F2.AircraftID = F1.AircraftID AND F1.FlightID < F2.FlightID
JOIN Aircraft AC ON AC.AircraftID = F1.AircraftID
JOIN Airline AL ON AL.AirlineID = AC.AirlineID""",
    8: """SELECT DISTINCT O.FlightNumber, R.FlightNumber, D.City, A.City
FROM Flight O
JOIN Flight R ON O.DepartureAirportID = R.ArrivalAirportID
  AND O.ArrivalAirportID = R.DepartureAirportID AND O.FlightID < R.FlightID
JOIN Airport D ON D.AirportID = O.DepartureAirportID
JOIN Airport A ON A.AirportID = O.ArrivalAirportID""",
    9: """SELECT C.CustomerID, C.FirstName, C.LastName FROM Customer C
LEFT JOIN (Booking B JOIN Ticket T ON T.BookingID = B.BookingID) ON B.CustomerID = C.CustomerID
WHERE T.TicketID IS NULL""",
    10: """SELECT DISTINCT F.FlightID, F.FlightNumber, F.DepartureTime, F.ArrivalTime, AC.Model, AC.Capacity
FROM Flight F JOIN Aircraft AC ON AC.AircraftID = F.AircraftID
WHERE EXISTS (SELECT 1 FROM Seat S WHERE S.AircraftID = F.AircraftID AND S.Class = 'Business')""",
    11: f"""SELECT DISTINCT P.PassengerID, P.FirstName, P.LastName, F.FlightNumber, T.SeatNumber,
       T.Price, F.BasePrice
FROM {TICKET_FLIGHT}
JOIN Passenger P ON P.PassengerID = T.PassengerID
JOIN Seat S ON S.AircraftID = T.AircraftID AND S.SeatNumber = T.SeatNumber
WHERE S.Class = 'Business' AND T.Price > F.BasePrice""",
    12: """SELECT P.PassengerID, P.FirstName, P.LastName FROM Passenger P
WHERE EXISTS (SELECT 1 FROM Ticket T WHERE T.PassengerID = P.PassengerID AND T.FlightID IS NOT NULL)
AND NOT EXISTS (
  SELECT 1 FROM Flight F
  JOIN Aircraft AC ON AC.AircraftID = F.AircraftID
  JOIN Airline AL ON AL.AirlineID = AC.AirlineID
  WHERE AL.Code = %(airline_code)s AND NOT EXISTS (
    SELECT 1 FROM Ticket T2 WHERE T2.PassengerID = P.PassengerID AND T2.FlightID = F.FlightID))""",
    13: """SELECT DISTINCT AL.Name, AL.Code, AC.Model, AC.Capacity
FROM Airline AL
JOIN Aircraft AC ON AC.AirlineID = AL.AirlineID
JOIN Flight F ON F.AircraftID = AC.AircraftID
JOIN Airport A ON A.AirportID = F.ArrivalAirportID
WHERE A.Country = %(country)s""",
    14: f"""SELECT C.CustomerID, C.FirstName, C.LastName FROM Customer C
WHERE EXISTS ({ONLINE}) OR EXISTS ({CASH})""",
    15: f"""SELECT DISTINCT P.PassengerID, P.FirstName, P.LastName, T.BookingID
FROM {TICKET_FLIGHT}
JOIN Passenger P ON P.PassengerID = T.PassengerID
JOIN Booking B ON B.BookingID = T.BookingID
JOIN Airport A ON A.AirportID = F.ArrivalAirportID
JOIN Payment PM ON PM.BookingID = B.BookingID
JOIN OnlinePayment O ON O.PaymentID = PM.PaymentID
WHERE A.Country = %(country)s""",
}
