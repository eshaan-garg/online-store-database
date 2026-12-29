-- PART 1: TABLES AND INDEXES

-- Delete the old tables first. Child tables go before parent tables.
DROP TABLE IF EXISTS Review;
DROP TABLE IF EXISTS WishListItem;
DROP TABLE IF EXISTS Shipment;
DROP TABLE IF EXISTS Payment;
DROP TABLE IF EXISTS OrderItem;
DROP TABLE IF EXISTS Orders;
DROP TABLE IF EXISTS OrderStatus;
DROP TABLE IF EXISTS Product;
DROP TABLE IF EXISTS Category;
DROP TABLE IF EXISTS Address;
DROP TABLE IF EXISTS Customer;


-- 1. Customer: a person with an account on the store
CREATE TABLE Customer (
    CustomerID   INT IDENTITY(1,1) PRIMARY KEY,
    FirstName    VARCHAR(50)  NOT NULL,
    LastName     VARCHAR(50)  NOT NULL,
    Email        VARCHAR(100) NOT NULL UNIQUE,
    Phone        VARCHAR(20)  NULL,          -- text, not a number: has dashes, can start with 0
    CreatedDate  DATE         NOT NULL DEFAULT GETDATE()
);


-- 2. Address: saved addresses, so returning customers don't retype them
CREATE TABLE Address (
    AddressID    INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID   INT          NOT NULL,
    Street       VARCHAR(100) NOT NULL,
    City         VARCHAR(50)  NOT NULL,
    State        CHAR(2)      NOT NULL,      -- always 2 letters, like WA
    ZipCode      VARCHAR(10)  NOT NULL,      -- text, not INT: keeps leading 0s and "98105-1234"
    IsDefault    BIT          NOT NULL DEFAULT 0,
    CONSTRAINT FK_Address_Customer FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID)
);


-- 3. Category: groups products (Electronics, Books, ...)
CREATE TABLE Category (
    CategoryID    INT IDENTITY(1,1) PRIMARY KEY,
    CategoryName  VARCHAR(50) NOT NULL UNIQUE
);


-- 4. Product: things we sell
CREATE TABLE Product (
    ProductID     INT IDENTITY(1,1) PRIMARY KEY,
    CategoryID    INT            NOT NULL,
    ProductName   VARCHAR(100)   NOT NULL,
    Description   VARCHAR(500)   NULL,
    CurrentPrice  DECIMAL(10,2)  NOT NULL,   -- what we charge today
    UnitCost      DECIMAL(10,2)  NOT NULL,   -- what it costs us today
    StockQty      INT            NOT NULL DEFAULT 0,
    IsActive      BIT            NOT NULL DEFAULT 1,
    CONSTRAINT FK_Product_Category FOREIGN KEY (CategoryID) REFERENCES Category(CategoryID),
    CONSTRAINT CK_Product_Price CHECK (CurrentPrice >= 0),
    CONSTRAINT CK_Product_Cost  CHECK (UnitCost >= 0),
    CONSTRAINT CK_Product_Stock CHECK (StockQty >= 0)
);


-- 5. OrderStatus: list of allowed statuses (Order Received, Shipped, ...)
CREATE TABLE OrderStatus (
    StatusID    INT IDENTITY(1,1) PRIMARY KEY,
    StatusName  VARCHAR(30) NOT NULL UNIQUE
);


-- 6. Orders: one order placed by one customer
-- (Called "Orders" because ORDER is a reserved word in SQL)
CREATE TABLE Orders (
    OrderID            INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID         INT       NOT NULL,
    ShippingAddressID  INT       NOT NULL,
    StatusID           INT       NOT NULL,
    OrderDate          DATETIME  NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_Orders_Customer FOREIGN KEY (CustomerID)        REFERENCES Customer(CustomerID),
    CONSTRAINT FK_Orders_Address  FOREIGN KEY (ShippingAddressID) REFERENCES Address(AddressID),
    CONSTRAINT FK_Orders_Status   FOREIGN KEY (StatusID)          REFERENCES OrderStatus(StatusID)
);


-- 7. OrderItem: which products are in which order (fixes the many-to-many
-- between Orders and Product). Saves the price and cost at the time of the sale.
CREATE TABLE OrderItem (
    OrderID    INT            NOT NULL,
    ProductID  INT            NOT NULL,
    Quantity   INT            NOT NULL,
    UnitPrice  DECIMAL(10,2)  NOT NULL,   -- price the customer actually paid
    UnitCost   DECIMAL(10,2)  NOT NULL,   -- our cost at that time (for profit)
    CONSTRAINT PK_OrderItem PRIMARY KEY (OrderID, ProductID),
    CONSTRAINT FK_OrderItem_Orders  FOREIGN KEY (OrderID)   REFERENCES Orders(OrderID),
    CONSTRAINT FK_OrderItem_Product FOREIGN KEY (ProductID) REFERENCES Product(ProductID),
    CONSTRAINT CK_OrderItem_Qty   CHECK (Quantity > 0),
    CONSTRAINT CK_OrderItem_Price CHECK (UnitPrice >= 0)
);


-- 8. Payment: how an order was paid, and the billing address
CREATE TABLE Payment (
    PaymentID         INT IDENTITY(1,1) PRIMARY KEY,
    OrderID           INT            NOT NULL,
    BillingAddressID  INT            NOT NULL,
    PaymentMethod     VARCHAR(20)    NOT NULL,
    Amount            DECIMAL(10,2)  NOT NULL,
    PaymentDate       DATETIME       NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_Payment_Orders  FOREIGN KEY (OrderID)          REFERENCES Orders(OrderID),
    CONSTRAINT FK_Payment_Address FOREIGN KEY (BillingAddressID) REFERENCES Address(AddressID),
    CONSTRAINT CK_Payment_Method CHECK (PaymentMethod IN ('Credit Card', 'Debit Card', 'PayPal', 'Gift Card')),
    CONSTRAINT CK_Payment_Amount CHECK (Amount > 0)
);


-- 9. Shipment: tracking info once an order leaves the warehouse
CREATE TABLE Shipment (
    ShipmentID      INT IDENTITY(1,1) PRIMARY KEY,
    OrderID         INT          NOT NULL UNIQUE,   -- one shipment per order
    Carrier         VARCHAR(30)  NOT NULL,
    TrackingNumber  VARCHAR(50)  NOT NULL,
    ShippedDate     DATE         NOT NULL,
    DeliveredDate   DATE         NULL,              -- NULL means not delivered yet
    CONSTRAINT FK_Shipment_Orders FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
    CONSTRAINT CK_Shipment_Dates CHECK (DeliveredDate IS NULL OR DeliveredDate >= ShippedDate)
);


-- 10. WishListItem: products a customer saved for later (many-to-many
-- between Customer and Product)
CREATE TABLE WishListItem (
    CustomerID  INT   NOT NULL,
    ProductID   INT   NOT NULL,
    DateAdded   DATE  NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_WishListItem PRIMARY KEY (CustomerID, ProductID),
    CONSTRAINT FK_WishList_Customer FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID),
    CONSTRAINT FK_WishList_Product  FOREIGN KEY (ProductID)  REFERENCES Product(ProductID)
);


-- 11. Review: a customer's star rating for a product
CREATE TABLE Review (
    ReviewID    INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID  INT           NOT NULL,
    ProductID   INT           NOT NULL,
    Rating      INT           NOT NULL,
    Comment     VARCHAR(500)  NULL,
    ReviewDate  DATE          NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_Review_Customer FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID),
    CONSTRAINT FK_Review_Product  FOREIGN KEY (ProductID)  REFERENCES Product(ProductID),
    CONSTRAINT CK_Review_Rating CHECK (Rating BETWEEN 1 AND 5),
    CONSTRAINT UQ_Review_OnePerProduct UNIQUE (CustomerID, ProductID)
);


-- Indexes. Primary keys and UNIQUE columns already have one.
CREATE INDEX IX_Product_Name       ON Product(ProductName);     -- customers search by name
CREATE INDEX IX_Product_Category   ON Product(CategoryID);      -- browse by category
CREATE INDEX IX_Orders_Customer    ON Orders(CustomerID);       -- "show my orders"
CREATE INDEX IX_Orders_Date        ON Orders(OrderDate);        -- monthly sales and profit
CREATE INDEX IX_OrderItem_Product  ON OrderItem(ProductID);     -- best sellers
CREATE INDEX IX_Address_Customer   ON Address(CustomerID);      -- load saved addresses at checkout
GO


-- PART 2: TEST DATA

-- Customers (IDs 1 to 10). Customer 10 has a wish list but never ordered.
INSERT INTO Customer (FirstName, LastName, Email, Phone, CreatedDate) VALUES
('Emma',   'Nguyen',  'emma.nguyen@email.com',  '206-555-0101', '2026-01-15'),
('Liam',   'Patel',   'liam.patel@email.com',   '206-555-0102', '2026-02-03'),
('Olivia', 'Kim',     'olivia.kim@email.com',   '425-555-0103', '2026-02-20'),
('Noah',   'Garcia',  'noah.garcia@email.com',  '253-555-0104', '2026-03-11'),
('Ava',    'Johnson', 'ava.johnson@email.com',  '206-555-0105', '2026-04-02'),
('Ethan',  'Lee',     'ethan.lee@email.com',    '360-555-0106', '2026-05-18'),
('Mia',    'Brown',   'mia.brown@email.com',    '425-555-0107', '2026-06-07'),
('Lucas',  'Chen',    'lucas.chen@email.com',   '206-555-0108', '2026-07-21'),
('Sophia', 'Davis',   'sophia.davis@email.com', NULL,           '2026-08-30'),
('Jacob',  'Wilson',  'jacob.wilson@email.com', '503-555-0110', '2026-09-14');


-- Addresses (IDs 1 to 12). Address 1-10 are each customer's default.
-- Emma (1) and Olivia (3) each have a second saved address.
INSERT INTO Address (CustomerID, Street, City, State, ZipCode, IsDefault) VALUES
(1,  '4512 University Way NE', 'Seattle',  'WA', '98105', 1),
(2,  '1200 Pine St',           'Seattle',  'WA', '98101', 1),
(3,  '88 Main St',             'Bellevue', 'WA', '98004', 1),
(4,  '301 Pacific Ave',        'Tacoma',   'WA', '98402', 1),
(5,  '77 Lake St',             'Kirkland', 'WA', '98033', 1),
(6,  '15 Harbor Ave',          'Olympia',  'WA', '98501', 1),
(7,  '920 Front St',           'Redmond',  'WA', '98052', 1),
(8,  '640 Broadway E',         'Seattle',  'WA', '98102', 1),
(9,  '25 Elm St',              'Boston',   'MA', '02108', 1),   -- zip starts with 0
(10, '410 NW 23rd Ave',        'Portland', 'OR', '97210', 1),
(1,  '1000 Stewart St',        'Seattle',  'WA', '98101', 0),   -- Emma's work address
(3,  '52 Oak Ln',              'Eugene',   'OR', '97401', 0);   -- Olivia's parents' house


-- Categories (IDs 1 to 5)
INSERT INTO Category (CategoryName) VALUES
('Electronics'), ('Books'), ('Clothing'), ('Home & Kitchen'), ('Sports');


-- Products (IDs 1 to 15)
-- Wireless Earbuds went UP from 49.99 to 59.99 in September.
-- Old orders still show 49.99 because OrderItem saves the price paid.
INSERT INTO Product (CategoryID, ProductName, Description, CurrentPrice, UnitCost, StockQty, IsActive) VALUES
(1, 'Wireless Earbuds',  'Bluetooth earbuds with charging case', 59.99, 25.00, 40, 1),
(1, 'Phone Charger',     'Fast USB-C charger',                    19.99,  6.00, 75, 1),
(1, 'Bluetooth Speaker', 'Small waterproof speaker',              49.99, 22.00, 12, 1),
(1, 'Laptop Stand',      'Adjustable aluminum stand',             34.99, 12.00,  8, 1),
(2, 'Intro to SQL',      'Beginner guide to databases',           39.99, 15.00, 20, 1),
(2, 'Mystery Novel',     'Best selling paperback',                14.99,  5.00, 30, 1),
(2, 'Easy Cookbook',     '100 simple recipes',                    24.99,  9.00,  3, 1),
(3, 'Husky Hoodie',      'Purple UW hoodie',                      54.99, 20.00, 25, 1),
(3, 'Rain Jacket',       'Light waterproof jacket',               79.99, 35.00, 10, 1),
(3, 'Running Socks',     'Pack of 3',                             12.99,  3.00, 60, 1),
(4, 'Coffee Maker',      '12 cup drip coffee maker',              89.99, 40.00,  5, 1),
(4, 'Water Bottle',      'Steel bottle, 32 oz',                   24.99,  7.00, 50, 1),
(4, 'Desk Lamp',         'LED lamp with USB port',                29.99, 11.00, 15, 1),
(5, 'Yoga Mat',          'Non-slip mat',                          29.99, 10.00, 18, 1),
(5, 'Soccer Ball',       'Size 5 ball',                           24.99,  9.00,  0, 0);  -- no longer sold


-- Order statuses (IDs 1 to 5)
INSERT INTO OrderStatus (StatusName) VALUES
('Order Received'), ('Processing'), ('Shipped'), ('Delivered'), ('Cancelled');


-- Orders (IDs 1 to 16), August to November 2026
INSERT INTO Orders (CustomerID, ShippingAddressID, StatusID, OrderDate) VALUES
(1, 1,  4, '2026-08-03 10:15'),   -- 1
(2, 2,  4, '2026-08-10 14:30'),   -- 2
(3, 12, 4, '2026-08-22 09:05'),   -- 3  shipped to Olivia's parents
(4, 4,  4, '2026-09-02 18:45'),   -- 4
(1, 11, 4, '2026-09-15 12:00'),   -- 5  shipped to Emma's work
(5, 5,  4, '2026-09-20 16:20'),   -- 6
(6, 6,  5, '2026-09-28 11:10'),   -- 7  cancelled
(7, 7,  4, '2026-10-01 08:30'),   -- 8
(2, 2,  4, '2026-10-05 19:00'),   -- 9
(8, 8,  4, '2026-10-12 13:25'),   -- 10
(9, 9,  3, '2026-10-25 15:40'),   -- 11
(3, 3,  3, '2026-10-30 10:00'),   -- 12
(1, 1,  2, '2026-11-02 09:45'),   -- 13
(7, 7,  2, '2026-11-03 17:30'),   -- 14
(5, 5,  1, '2026-11-04 20:15'),   -- 15
(4, 4,  1, '2026-11-05 07:50');   -- 16


-- Order items (OrderID, ProductID, Quantity, price paid, our cost)
INSERT INTO OrderItem (OrderID, ProductID, Quantity, UnitPrice, UnitCost) VALUES
(1,  1, 1, 49.99, 25.00),   -- earbuds at the OLD price
(1,  2, 2, 19.99,  6.00),
(2,  1, 1, 49.99, 25.00),   -- earbuds at the OLD price
(2,  5, 1, 39.99, 15.00),
(3,  8, 2, 54.99, 20.00),
(3, 10, 3, 12.99,  3.00),
(4, 11, 1, 89.99, 40.00),
(4, 12, 2, 24.99,  7.00),
(5,  5, 1, 39.99, 15.00),
(5,  6, 2, 14.99,  5.00),
(6, 14, 1, 29.99, 10.00),
(6, 12, 1, 24.99,  7.00),
(6, 10, 2, 12.99,  3.00),
(7,  9, 1, 79.99, 35.00),
(8,  1, 1, 59.99, 25.00),
(8,  3, 1, 49.99, 22.00),
(9,  8, 1, 54.99, 20.00),
(9, 13, 1, 29.99, 11.00),
(10, 1, 2, 59.99, 25.00),
(10, 2, 1, 19.99,  6.00),
(11, 7, 1, 24.99,  9.00),
(11, 11, 1, 89.99, 40.00),
(12, 4, 1, 34.99, 12.00),
(12, 1, 1, 59.99, 25.00),
(13, 9, 1, 79.99, 35.00),
(13, 10, 2, 12.99,  3.00),
(14, 12, 3, 24.99,  7.00),
(15, 3, 1, 49.99, 22.00),
(16, 6, 1, 14.99,  5.00),
(16, 5, 1, 39.99, 15.00);


-- Payments (one for every order except the cancelled order 7)
INSERT INTO Payment (OrderID, BillingAddressID, PaymentMethod, Amount, PaymentDate) VALUES
(1,  1, 'Credit Card',  89.97, '2026-08-03 10:15'),
(2,  2, 'PayPal',       89.98, '2026-08-10 14:30'),
(3,  3, 'Debit Card',  148.95, '2026-08-22 09:05'),
(4,  4, 'Credit Card', 139.97, '2026-09-02 18:45'),
(5,  1, 'Credit Card',  69.97, '2026-09-15 12:00'),
(6,  5, 'Gift Card',    80.96, '2026-09-20 16:20'),
(8,  7, 'PayPal',      109.98, '2026-10-01 08:30'),
(9,  2, 'PayPal',       84.98, '2026-10-05 19:00'),
(10, 8, 'Credit Card', 139.97, '2026-10-12 13:25'),
(11, 9, 'Debit Card',  114.98, '2026-10-25 15:40'),
(12, 3, 'Debit Card',   94.98, '2026-10-30 10:00'),
(13, 1, 'Credit Card', 105.97, '2026-11-02 09:45'),
(14, 7, 'PayPal',       74.97, '2026-11-03 17:30'),
(15, 5, 'Gift Card',    49.99, '2026-11-04 20:15'),
(16, 4, 'Credit Card',  54.98, '2026-11-05 07:50');


-- Shipments (orders that left the warehouse). NULL DeliveredDate = still on the way.
INSERT INTO Shipment (OrderID, Carrier, TrackingNumber, ShippedDate, DeliveredDate) VALUES
(1,  'UPS',   '1Z999AA10001', '2026-08-05', '2026-08-08'),
(2,  'USPS',  '9400100000001', '2026-08-12', '2026-08-15'),
(3,  'FedEx', '770000000003', '2026-08-24', '2026-08-28'),
(4,  'UPS',   '1Z999AA10004', '2026-09-04', '2026-09-08'),
(5,  'USPS',  '9400100000005', '2026-09-17', '2026-09-20'),
(6,  'UPS',   '1Z999AA10006', '2026-09-22', '2026-09-26'),
(8,  'FedEx', '770000000008', '2026-10-03', '2026-10-06'),
(9,  'USPS',  '9400100000009', '2026-10-07', '2026-10-10'),
(10, 'UPS',   '1Z999AA10010', '2026-10-14', '2026-10-17'),
(11, 'FedEx', '770000000011', '2026-10-27', NULL),
(12, 'UPS',   '1Z999AA10012', '2026-11-01', NULL);


-- Wish lists
INSERT INTO WishListItem (CustomerID, ProductID, DateAdded) VALUES
(1,  9,  '2026-08-20'),
(1,  11, '2026-10-02'),
(2,  3,  '2026-09-01'),
(3,  14, '2026-09-10'),
(3,  15, '2026-09-11'),
(4,  1,  '2026-10-15'),
(5,  4,  '2026-10-20'),
(6,  9,  '2026-10-01'),
(10, 1,  '2026-09-20'),
(10, 8,  '2026-09-20'),
(10, 13, '2026-10-05');


-- Reviews (each one is for a product that customer bought)
INSERT INTO Review (CustomerID, ProductID, Rating, Comment, ReviewDate) VALUES
(1, 1,  5, 'Great sound for the price',      '2026-08-12'),
(2, 1,  4, 'Good, but the case is a bit big', '2026-08-18'),
(2, 5,  5, 'Helped me a lot in class',        '2026-08-20'),
(3, 8,  5, 'Super warm and comfy',            '2026-09-01'),
(4, 11, 4, 'Makes good coffee',               '2026-09-12'),
(1, 6,  3, 'Guessed the ending early',        '2026-09-25'),
(5, 14, 4, 'Nice grip',                       '2026-09-30'),
(7, 3,  2, 'Battery dies fast',               '2026-10-10'),
(8, 1,  5, 'Love them',                       '2026-10-20'),
(2, 8,  4, 'Runs a little big',               '2026-10-14');
GO


-- PART 3: USE CASE QUERIES

-- Use case 1: A customer sees their wish list (customer 1, Emma)
SELECT p.ProductName, p.CurrentPrice, w.DateAdded,
       CASE WHEN p.StockQty > 0 THEN 'In stock' ELSE 'Out of stock' END AS Availability
FROM WishListItem AS w
JOIN Product AS p ON p.ProductID = w.ProductID
WHERE w.CustomerID = 1
ORDER BY w.DateAdded DESC;


-- Use case 2: A customer sees their pending orders and the status of each
-- "Pending" = not delivered and not cancelled yet
SELECT o.OrderID, o.OrderDate, s.StatusName,
       SUM(oi.Quantity)                AS ItemCount,
       SUM(oi.Quantity * oi.UnitPrice) AS OrderTotal
FROM Orders AS o
JOIN OrderStatus AS s  ON s.StatusID = o.StatusID
JOIN OrderItem   AS oi ON oi.OrderID = o.OrderID
WHERE o.CustomerID = 1
  AND s.StatusName NOT IN ('Delivered', 'Cancelled')
GROUP BY o.OrderID, o.OrderDate, s.StatusName
ORDER BY o.OrderDate DESC;


-- Use case 3: Top 10 best selling products for a given month (October 2026)
SELECT TOP 10
    p.ProductID,
    p.ProductName,
    SUM(oi.Quantity)                AS UnitsSold,
    SUM(oi.Quantity * oi.UnitPrice) AS Revenue
FROM OrderItem AS oi
JOIN Orders  AS o ON o.OrderID   = oi.OrderID
JOIN Product AS p ON p.ProductID = oi.ProductID
WHERE YEAR(o.OrderDate) = 2026 AND MONTH(o.OrderDate) = 10
  AND o.StatusID <> 5                -- don't count cancelled orders
GROUP BY p.ProductID, p.ProductName
ORDER BY UnitsSold DESC, Revenue DESC;


-- Use case 4: Profit for a given month, and for the whole year
-- October 2026
SELECT SUM(oi.Quantity * oi.UnitPrice)                 AS Revenue,
       SUM(oi.Quantity * oi.UnitCost)                  AS Cost,
       SUM(oi.Quantity * (oi.UnitPrice - oi.UnitCost)) AS Profit
FROM OrderItem AS oi
JOIN Orders AS o ON o.OrderID = oi.OrderID
WHERE YEAR(o.OrderDate) = 2026 AND MONTH(o.OrderDate) = 10
  AND o.StatusID <> 5;

-- All of 2026
SELECT SUM(oi.Quantity * oi.UnitPrice)                 AS Revenue,
       SUM(oi.Quantity * oi.UnitCost)                  AS Cost,
       SUM(oi.Quantity * (oi.UnitPrice - oi.UnitCost)) AS Profit
FROM OrderItem AS oi
JOIN Orders AS o ON o.OrderID = oi.OrderID
WHERE YEAR(o.OrderDate) = 2026
  AND o.StatusID <> 5;

-- Same thing, but every month side by side
SELECT YEAR(o.OrderDate)  AS SalesYear,
       MONTH(o.OrderDate) AS SalesMonth,
       SUM(oi.Quantity * (oi.UnitPrice - oi.UnitCost)) AS Profit
FROM OrderItem AS oi
JOIN Orders AS o ON o.OrderID = oi.OrderID
WHERE o.StatusID <> 5
GROUP BY YEAR(o.OrderDate), MONTH(o.OrderDate)
ORDER BY SalesYear, SalesMonth;


-- Use case 5: Customers search for products by name
SELECT p.ProductName, c.CategoryName, p.CurrentPrice, p.StockQty
FROM Product AS p
JOIN Category AS c ON c.CategoryID = p.CategoryID
WHERE p.ProductName LIKE '%speaker%'
  AND p.IsActive = 1;


-- Use case 6: At checkout, load a returning customer's saved addresses
-- (default address shows first, so they don't have to retype anything)
SELECT AddressID, Street, City, State, ZipCode, IsDefault
FROM Address
WHERE CustomerID = 1
ORDER BY IsDefault DESC;


-- Use case 7: Old orders still show the price the customer paid,
-- even after the product price changed
SELECT o.OrderID, o.OrderDate, p.ProductName,
       oi.UnitPrice     AS PricePaid,
       p.CurrentPrice   AS PriceToday
FROM OrderItem AS oi
JOIN Orders  AS o ON o.OrderID   = oi.OrderID
JOIN Product AS p ON p.ProductID = oi.ProductID
WHERE oi.UnitPrice <> p.CurrentPrice;


-- Use case 8: Customers see the average rating of each product
SELECT p.ProductName,
       COUNT(r.ReviewID)                    AS NumReviews,
       AVG(CAST(r.Rating AS DECIMAL(3,2)))  AS AvgRating
FROM Product AS p
LEFT JOIN Review AS r ON r.ProductID = p.ProductID
GROUP BY p.ProductName
ORDER BY AvgRating DESC;


-- Use case 9: Track packages that shipped but haven't arrived yet
SELECT o.OrderID, c.FirstName + ' ' + c.LastName AS CustomerName,
       sh.Carrier, sh.TrackingNumber, sh.ShippedDate,
       DATEDIFF(DAY, sh.ShippedDate, GETDATE()) AS DaysInTransit
FROM Shipment AS sh
JOIN Orders   AS o ON o.OrderID    = sh.OrderID
JOIN Customer AS c ON c.CustomerID = o.CustomerID
WHERE sh.DeliveredDate IS NULL;


-- Use case 10: Staff find products running low so they can restock
SELECT ProductName, StockQty
FROM Product
WHERE IsActive = 1 AND StockQty < 10
ORDER BY StockQty;


-- Use case 11: Marketing finds customers who have a wish list but never ordered
-- (good people to send a coupon to)
-- A cancelled order (StatusID 5) doesn't count as ordering, the same rule
-- vw_CustomerCRMSegments uses, so customer 6 (Ethan) is still a lead
SELECT c.CustomerID, c.FirstName, c.LastName, c.Email,
       COUNT(w.ProductID) AS WishListSize
FROM Customer AS c
JOIN WishListItem AS w ON w.CustomerID = c.CustomerID
WHERE c.CustomerID NOT IN (SELECT CustomerID FROM Orders WHERE StatusID <> 5)
GROUP BY c.CustomerID, c.FirstName, c.LastName, c.Email;
GO


-- PART 4: EXTRA STORED PROCEDURE (not required)

-- The project does not need a stored procedure anymore, so this is extra.
-- It is temporary (the name starts with #) because our login cannot save
-- a normal one. It goes away when you disconnect.


-- Delete the old copy first, in case this was already run.
DROP PROCEDURE IF EXISTS #usp_TopSellingProducts;
GO


-- Top 10 best selling products for a month
CREATE PROCEDURE #usp_TopSellingProducts
    @Year  INT,
    @Month INT
AS
BEGIN
    SELECT TOP 10
        p.ProductID,
        p.ProductName,
        SUM(oi.Quantity)                AS UnitsSold,
        SUM(oi.Quantity * oi.UnitPrice) AS Revenue
    FROM OrderItem AS oi
    JOIN Orders  AS o ON o.OrderID   = oi.OrderID
    JOIN Product AS p ON p.ProductID = oi.ProductID
    WHERE YEAR(o.OrderDate)  = @Year
      AND MONTH(o.OrderDate) = @Month
      AND o.StatusID <> 5                -- don't count cancelled orders
    GROUP BY p.ProductID, p.ProductName
    ORDER BY UnitsSold DESC, Revenue DESC;
END;
GO


-- Run it for October 2026, then September 2026
EXEC #usp_TopSellingProducts @Year = 2026, @Month = 10;
EXEC #usp_TopSellingProducts @Year = 2026, @Month = 9;
