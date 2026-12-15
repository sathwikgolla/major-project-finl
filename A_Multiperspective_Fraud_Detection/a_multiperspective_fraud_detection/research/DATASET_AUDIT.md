# Dataset audit

SHA256 4cb338c313f454a7cff4fe4537e83c24856a238cc9f75328489daf47f375a244

Rows, columns (2606, 20) Exact duplicates 0 Repeated IDs 55 Extra occurrences 71 Conflicting groups 31 Flow-shaped IDs 2606

Zero quantity 252 Zero amount 61 Negatives 0 Invalid dates 0

The original views map 0 to no fraud and 1 to fraud. No adjudication protocol, collection provenance or linkage key establishes this meaning independently. Two IPv4-like strings followed by ports and a protocol-like number resemble network flows. Their origin is unverified. Exclude identifiers, postal codes, SKU, ASIN and potentially post-outcome Status. Quantity zero and absent amounts may encode cancellation. Investigate upstream before use. Only two days preclude temporal conclusions. Consider the [ULB card benchmark](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) for a separate validation with a different schema.

~~~
                       dtype  missing  unique
Order_ID                str        0    2535
PDate                   str        0       2
Status                  str        0       5
Fulfilment              str        0       2
Sales_Channel           str        0       2
ship_service_level      str        0       2
Style                   str        0     608
SKU                     str        0    1351
Category                str        0       8
PSize                   str        0      11
ASIN                    str        0    1351
Qty                   int64        0       5
currency                str      170       1
Amount              float64      170     306
payment_by              str        0       3
ship_city               str        2     733
ship_state              str        2      40
ship_postal_code    float64        2    1372
ship_country            str        2       1
Label                 int64        0       2 
                    count           mean            std       min       25%       50%        75%       max
Qty               2606.0       0.912510       0.411006       0.0       1.0       1.0       1.00      15.0
Amount            2436.0     623.931798     276.333900       0.0     432.0     574.0     771.00    2224.0
ship_postal_code  2604.0  470669.221966  193704.252116  110001.0  390007.5  500032.0  600043.25  855115.0
Label             2606.0       0.477360       0.499583       0.0       0.0       0.0       1.00       1.0 
~~~

## PDate 

Most frequent values by label, up to 15
~~~
 Label       0    1
PDate             
04-30-22  774  707
04-29-22  588  537 
~~~

## Status 

Most frequent values by label, up to 15
~~~
 Label                           0    1
Status                                
Shipped                       935  847
Shipped - Delivered to Buyer  226  218
Cancelled                     187  166
Shipped - Returned to Seller   13   13
Shipped - Rejected by Buyer     1    0 
~~~

## Fulfilment 

Most frequent values by label, up to 15
~~~
 Label          0    1
Fulfilment           
Amazon      1068  967
Merchant     294  277 
~~~

## Sales_Channel 

Most frequent values by label, up to 15
~~~
 Label             0     1
Sales_Channel            
Amazon.in      1360  1244
Non-Amazon        2     0 
~~~

## ship_service_level 

Most frequent values by label, up to 15
~~~
 Label                  0    1
ship_service_level           
Expedited           1052  952
Standard             310  292 
~~~

## Style 

Most frequent values by label, up to 15
~~~
 Label     0   1
Style          
JNE3405  56  27
SET324   31  35
J0003    34  30
J0341    35  21
J0230    24  27
SET268   24  18
SET345   19  22
JNE3373  13  28
JNE3567  15  16
SET347   16  12
SET291   13  14
SET398   14  12
SET110   14  11
JNE3465  13  12
JNE3399  12  11 
~~~

## Category 

Most frequent values by label, up to 15
~~~
 Label            0    1
Category               
Set            546  520
kurta          541  481
Western Dress  131  120
Top            129   98
Blouse           7   10
Ethnic Dress     6    9
Bottom           2    3
Saree            0    3 
~~~

## PSize 

Most frequent values by label, up to 15
~~~
 Label    0    1
PSize          
M      248  202
XL     238  188
L      193  221
XXL    191  207
3XL    181  155
S      174  155
XS     121   95
6XL      8    8
5XL      2    8
Free     4    4
4XL      2    1 
~~~

## Qty 

Most frequent values by label, up to 15
~~~
 Label     0     1
Qty              
1      1219  1125
0       137   115
2         5     3
15        1     0
3         0     1 
~~~

## currency 

Most frequent values by label, up to 15
~~~
 Label        0     1
currency            
INR       1269  1167 
~~~

## Amount 

Most frequent values by label, up to 15
~~~
 Label              0    1
Amount                   
(-0.001, 399.0]  282  266
(636.0, 801.0]   255  240
(511.0, 636.0]   252  235
(801.0, 2224.0]  248  231
(399.0, 511.0]   232  195 
~~~

## payment_by 

Most frequent values by label, up to 15
~~~
 Label          0    1
payment_by           
Credit Card  863  806
Debit card   471  408
Cash          28   30 
~~~

## ship_city 

Most frequent values by label, up to 15
~~~
 Label        0   1
ship_city         
BENGALURU  109  99
HYDERABAD   98  81
MUMBAI      60  60
CHENNAI     53  51
NEW DELHI   49  55
PUNE        37  30
KOLKATA     31  19
GURUGRAM    23  21
LUCKNOW     20  13
THANE       19  14
NOIDA       15  16
PATNA       15  14
AHMEDABAD   18  11
VADODARA    15  12
NAGPUR      14   9 
~~~

## ship_state 

Most frequent values by label, up to 15
~~~
 Label             0    1
ship_state              
MAHARASHTRA     238  207
KARNATAKA       168  160
TELANGANA       133  111
TAMIL NADU      111  109
UTTAR PRADESH   121   91
WEST BENGAL      78   55
DELHI            54   60
Gujarat          57   52
KERALA           56   42
HARYANA          48   49
ANDHRA PRADESH   47   49
BIHAR            36   30
MADHYA PRADESH   28   25
ODISHA           23   29
RAJASTHAN        26   25 
~~~

## ship_country 

Most frequent values by label, up to 15
~~~
 Label            0     1
ship_country            
IN            1360  1244 
~~~

## Label 

Most frequent values by label, up to 15
~~~
 Label     0     1
Label            
0      1362     0
1         0  1244 
~~~
