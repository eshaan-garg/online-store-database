/* Extra report queries for the online store database (SQL Server, T-SQL).
   Run schema_and_data.sql first so the tables and test data exist. */


/* Report 1: For each payment method, how many payments and how much money, most used first */
SELECT PaymentMethod,
       COUNT(*) AS NumPayments,
       SUM(Amount) AS TotalAmount
FROM Payment
GROUP BY PaymentMethod
ORDER BY NumPayments DESC, TotalAmount DESC;


/* Report 2: Units sold per category, no cancelled orders, most units first */
SELECT c.CategoryName,
       SUM(oi.Quantity) AS UnitsSold
FROM OrderItem AS oi
JOIN Orders AS o ON o.OrderID = oi.OrderID
JOIN OrderStatus AS s ON s.StatusID = o.StatusID
JOIN Product AS p ON p.ProductID = oi.ProductID
JOIN Category AS c ON c.CategoryID = p.CategoryID
WHERE s.StatusName <> 'Cancelled'
GROUP BY c.CategoryName
ORDER BY UnitsSold DESC;


/* Report 3: Customers who spent more than $200, no cancelled orders */
SELECT c.FirstName,
       c.LastName,
       SUM(oi.Quantity * oi.UnitPrice) AS TotalSpent
FROM Customer AS c
JOIN Orders AS o ON o.CustomerID = c.CustomerID
JOIN OrderStatus AS s ON s.StatusID = o.StatusID
JOIN OrderItem AS oi ON oi.OrderID = o.OrderID
WHERE s.StatusName <> 'Cancelled'
GROUP BY c.CustomerID, c.FirstName, c.LastName
HAVING SUM(oi.Quantity * oi.UnitPrice) > 200
ORDER BY TotalSpent DESC;


/* Report 4: Products that have never been ordered */
SELECT p.ProductID,
       p.ProductName
FROM Product AS p
LEFT JOIN OrderItem AS oi ON oi.ProductID = p.ProductID
WHERE oi.ProductID IS NULL;


/* Report 5: Average days from shipped to delivered for each carrier, delivered packages only */
SELECT Carrier,
       AVG(CAST(DATEDIFF(DAY, ShippedDate, DeliveredDate) AS DECIMAL(5,2))) AS AvgDays
FROM Shipment
WHERE DeliveredDate IS NOT NULL
GROUP BY Carrier
ORDER BY AvgDays ASC, Carrier ASC;
