/* ============================================================================
   analytics_views.sql
   BI / CRM analytics layer for the Online Store Database (SQL Server, T-SQL).

   Run schema_and_data.sql first so the base tables and test data exist.
   Each view below is written so it can be opened directly in Excel
   (Data > Get Data > From Database > From SQL Server Database) or used as
   a Power BI data source, with no extra transformation required.

   Business rule used throughout: StatusID = 5 ("Cancelled") is excluded
   from every revenue/profit/units calculation, since a cancelled order
   was never actually fulfilled.
   ============================================================================ */


/* ----------------------------------------------------------------------------
   View 1: vw_ExecutiveKPIs
   One row of headline numbers for a dashboard's top KPI cards.
     - TotalRevenue           : sum of quantity * price paid, non-cancelled orders
     - TotalProfit            : sum of quantity * (price paid - unit cost)
     - TotalOrders            : count of distinct non-cancelled orders
     - AvgOrderValue (AOV)    : TotalRevenue / TotalOrders
     - RepeatCustomerRatePct  : % of ordering customers with more than 1 order
---------------------------------------------------------------------------- */
DROP VIEW IF EXISTS vw_ExecutiveKPIs;
GO

CREATE VIEW vw_ExecutiveKPIs AS
WITH ValidOrderItems AS (
    -- order items, with the order's owner, excluding cancelled orders
    SELECT oi.OrderID, oi.Quantity, oi.UnitPrice, oi.UnitCost, o.CustomerID
    FROM OrderItem AS oi
    JOIN Orders    AS o ON o.OrderID = oi.OrderID
    WHERE o.StatusID <> 5
),
CustomerOrderCounts AS (
    -- how many distinct orders each customer has placed
    SELECT CustomerID, COUNT(DISTINCT OrderID) AS OrderCount
    FROM ValidOrderItems
    GROUP BY CustomerID
)
SELECT
    SUM(voi.Quantity * voi.UnitPrice)                                   AS TotalRevenue,
    SUM(voi.Quantity * (voi.UnitPrice - voi.UnitCost))                  AS TotalProfit,
    COUNT(DISTINCT voi.OrderID)                                         AS TotalOrders,
    CAST(SUM(voi.Quantity * voi.UnitPrice) AS DECIMAL(12,2))
        / NULLIF(COUNT(DISTINCT voi.OrderID), 0)                        AS AvgOrderValue,
    CAST(100.0 * (SELECT COUNT(*) FROM CustomerOrderCounts WHERE OrderCount > 1)
        / NULLIF((SELECT COUNT(*) FROM CustomerOrderCounts), 0) AS DECIMAL(5,2))
                                                                         AS RepeatCustomerRatePct
FROM ValidOrderItems AS voi;
GO


/* ----------------------------------------------------------------------------
   View 2: vw_MonthlyRevenueByCategory
   One row per year/month/category. Feeds a revenue-by-category trend chart
   or a Power BI matrix visual.
---------------------------------------------------------------------------- */
DROP VIEW IF EXISTS vw_MonthlyRevenueByCategory;
GO

CREATE VIEW vw_MonthlyRevenueByCategory AS
SELECT
    YEAR(o.OrderDate)                                        AS SalesYear,
    MONTH(o.OrderDate)                                       AS SalesMonth,
    c.CategoryName,
    SUM(oi.Quantity)                                         AS UnitsSold,
    SUM(oi.Quantity * oi.UnitPrice)                          AS Revenue,
    SUM(oi.Quantity * (oi.UnitPrice - oi.UnitCost))          AS Profit,
    CAST(100.0 * SUM(oi.Quantity * (oi.UnitPrice - oi.UnitCost))
        / NULLIF(SUM(oi.Quantity * oi.UnitPrice), 0) AS DECIMAL(5,2))
                                                              AS MarginPct
FROM OrderItem AS oi
JOIN Orders   AS o ON o.OrderID   = oi.OrderID
JOIN Product  AS p ON p.ProductID = oi.ProductID
JOIN Category AS c ON c.CategoryID = p.CategoryID
WHERE o.StatusID <> 5
GROUP BY YEAR(o.OrderDate), MONTH(o.OrderDate), c.CategoryName;
GO


/* ----------------------------------------------------------------------------
   View 3: vw_CustomerCRMSegments
   One row per customer, with a rule-based CRM segment label. Designed so a
   marketing user can filter the Excel export to one segment and act on it
   (e.g. coupon the "Wish-List Lead - No Order" list).

   Segment rules (checked in this order):
     1. VIP                        : 3+ orders OR $200+ lifetime spend
     2. Wish-List Lead - No Order  : never ordered, but has wish-list items
     3. No Activity                : never ordered and nothing on a wish list
     4. At-Risk                    : has ordered, but not in the last 90 days
     5. Active                     : has ordered within the last 90 days
---------------------------------------------------------------------------- */
DROP VIEW IF EXISTS vw_CustomerCRMSegments;
GO

CREATE VIEW vw_CustomerCRMSegments AS
WITH CustomerOrders AS (
    SELECT
        o.CustomerID,
        COUNT(DISTINCT o.OrderID)        AS TotalOrders,
        SUM(oi.Quantity * oi.UnitPrice)  AS TotalSpend,
        MAX(o.OrderDate)                 AS LastOrderDate
    FROM Orders    AS o
    JOIN OrderItem AS oi ON oi.OrderID = o.OrderID
    WHERE o.StatusID <> 5
    GROUP BY o.CustomerID
),
CustomerWishlist AS (
    SELECT CustomerID, COUNT(*) AS WishListCount
    FROM WishListItem
    GROUP BY CustomerID
)
SELECT
    cust.CustomerID,
    cust.FirstName + ' ' + cust.LastName   AS CustomerName,
    ISNULL(co.TotalOrders, 0)              AS TotalOrders,
    ISNULL(co.TotalSpend, 0)               AS TotalSpend,
    co.LastOrderDate,
    ISNULL(wl.WishListCount, 0)            AS WishListCount,
    CASE
        WHEN ISNULL(co.TotalOrders, 0) >= 3 OR ISNULL(co.TotalSpend, 0) >= 200
            THEN 'VIP'
        WHEN ISNULL(co.TotalOrders, 0) = 0 AND ISNULL(wl.WishListCount, 0) > 0
            THEN 'Wish-List Lead - No Order'
        WHEN ISNULL(co.TotalOrders, 0) = 0
            THEN 'No Activity'
        WHEN DATEDIFF(DAY, co.LastOrderDate, GETDATE()) > 90
            THEN 'At-Risk'
        ELSE 'Active'
    END AS Segment
FROM Customer AS cust
LEFT JOIN CustomerOrders   AS co ON co.CustomerID = cust.CustomerID
LEFT JOIN CustomerWishlist AS wl ON wl.CustomerID = cust.CustomerID;
GO


/* ----------------------------------------------------------------------------
   View 4: vw_ProductPerformance
   One row per product. WishlistConversionRatePct answers "of the customers
   who wish-listed this product, what share went on to actually buy it?" -
   a lead-to-sale conversion metric for the catalog team. NULL means the
   product has never been wish-listed, so a rate can't be calculated.
---------------------------------------------------------------------------- */
DROP VIEW IF EXISTS vw_ProductPerformance;
GO

CREATE VIEW vw_ProductPerformance AS
WITH ProductSales AS (
    SELECT oi.ProductID, SUM(oi.Quantity) AS UnitsSold
    FROM OrderItem AS oi
    JOIN Orders    AS o ON o.OrderID = oi.OrderID
    WHERE o.StatusID <> 5
    GROUP BY oi.ProductID
),
ProductWishlist AS (
    SELECT ProductID,
           COUNT(*)                   AS WishListAdds,
           COUNT(DISTINCT CustomerID) AS WishlistCustomers
    FROM WishListItem
    GROUP BY ProductID
),
WishlistConverted AS (
    -- wish-listing customers who later bought that same product
    SELECT w.ProductID, COUNT(DISTINCT w.CustomerID) AS ConvertedCustomers
    FROM WishListItem AS w
    JOIN Orders    AS o  ON o.CustomerID = w.CustomerID
    JOIN OrderItem AS oi ON oi.OrderID = o.OrderID AND oi.ProductID = w.ProductID
    WHERE o.StatusID <> 5
    GROUP BY w.ProductID
)
SELECT
    p.ProductID,
    p.ProductName,
    c.CategoryName,
    p.CurrentPrice,
    ISNULL(ps.UnitsSold, 0)     AS UnitsSold,
    ISNULL(pw.WishListAdds, 0)  AS WishListAdds,
    CASE
        WHEN ISNULL(pw.WishlistCustomers, 0) = 0 THEN NULL
        ELSE CAST(100.0 * ISNULL(wc.ConvertedCustomers, 0) / pw.WishlistCustomers AS DECIMAL(5,2))
    END AS WishlistConversionRatePct
FROM Product  AS p
JOIN Category AS c  ON c.CategoryID = p.CategoryID
LEFT JOIN ProductSales      AS ps ON ps.ProductID = p.ProductID
LEFT JOIN ProductWishlist   AS pw ON pw.ProductID = p.ProductID
LEFT JOIN WishlistConverted AS wc ON wc.ProductID = p.ProductID;
GO


/* ----------------------------------------------------------------------------
   Bonus: usp_ExecutiveKPIs_ByDateRange
   Parameterized version of vw_ExecutiveKPIs for ad-hoc "KPIs for last
   quarter" style requests from a BI tool. Pass NULL for either parameter
   to leave that bound open.
---------------------------------------------------------------------------- */
DROP PROCEDURE IF EXISTS usp_ExecutiveKPIs_ByDateRange;
GO

CREATE PROCEDURE usp_ExecutiveKPIs_ByDateRange
    @StartDate DATE = NULL,
    @EndDate   DATE = NULL
AS
BEGIN
    SET NOCOUNT ON;

    WITH ValidOrderItems AS (
        SELECT oi.OrderID, oi.Quantity, oi.UnitPrice, oi.UnitCost, o.CustomerID
        FROM OrderItem AS oi
        JOIN Orders    AS o ON o.OrderID = oi.OrderID
        WHERE o.StatusID <> 5
          AND (@StartDate IS NULL OR o.OrderDate >= @StartDate)
          AND (@EndDate   IS NULL OR o.OrderDate <  DATEADD(DAY, 1, @EndDate))
    ),
    CustomerOrderCounts AS (
        SELECT CustomerID, COUNT(DISTINCT OrderID) AS OrderCount
        FROM ValidOrderItems
        GROUP BY CustomerID
    )
    SELECT
        SUM(voi.Quantity * voi.UnitPrice)                                  AS TotalRevenue,
        SUM(voi.Quantity * (voi.UnitPrice - voi.UnitCost))                 AS TotalProfit,
        COUNT(DISTINCT voi.OrderID)                                       AS TotalOrders,
        CAST(SUM(voi.Quantity * voi.UnitPrice) AS DECIMAL(12,2))
            / NULLIF(COUNT(DISTINCT voi.OrderID), 0)                      AS AvgOrderValue,
        CAST(100.0 * (SELECT COUNT(*) FROM CustomerOrderCounts WHERE OrderCount > 1)
            / NULLIF((SELECT COUNT(*) FROM CustomerOrderCounts), 0) AS DECIMAL(5,2))
                                                                           AS RepeatCustomerRatePct
    FROM ValidOrderItems AS voi;
END;
GO


/* ----------------------------------------------------------------------------
   Quick smoke test - run after creating the views above.
---------------------------------------------------------------------------- */
SELECT * FROM vw_ExecutiveKPIs;
SELECT * FROM vw_MonthlyRevenueByCategory ORDER BY SalesYear, SalesMonth, CategoryName;
SELECT * FROM vw_CustomerCRMSegments ORDER BY Segment, CustomerName;
SELECT * FROM vw_ProductPerformance ORDER BY UnitsSold DESC;
EXEC usp_ExecutiveKPIs_ByDateRange @StartDate = '2026-10-01', @EndDate = '2026-10-31';
