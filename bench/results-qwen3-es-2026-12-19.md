phrases: 25
raw model reads the digits:      16/25
rules + model, first attempt:    23/25
rules + check + retry ladder:    24/25

| # | Phrase | Raw model | Heard without rules | With rules |
|---|---|---|---|---|
| 1 | La empresa ganó 2.345.678 $ en 2025. | ok | La empresa ganó $2.345678 en 2025. | ok |
| 2 | La factura de 17.849,35 € ya está pagada. | ok | La factura de $17.849,35 ya está pagada. | ok |
| 3 | La reunión es el 2027-03-04 a las 17:45. | ok | La reunión es el 2027-03-04 a las 17.45. | ok |
| 4 | El beneficio cayó un −12,75 % en el trimestre. | WRONG | El beneficio cayó un 12,55% en el trimestre. | ok |
| 5 | Llame al número +34 600 000 001. | WRONG | Llame al número BLUES 34600-1001. | WRONG |
| 6 | La grabación empezó a las 17:45:08. | ok | La grabación empezó a las 17.45.08. | WRONG |
| 7 | La dosis es de 0,025 mg al día. | WRONG | La dosis es de 0,25 mg al día. | ok |
| 8 | El número de lote es 00084721. | WRONG | El número del lote es 184721. | ok |
| 9 | Los ingresos llegaron a 999.999.999.999 euros. | ok | Los ingresos llegaron a 999-999-999-999 euros. | ok |
| 10 | Vinieron más de 237.000 personas. | ok | Vinieron más de 237,000 personas. | ok |
| 11 | El informe se entrega antes del 1 de enero de 2027. | ok | El informe se entrega antes del 1 de enero de 2027. | ok |
| 12 | En 1991 compraron 22 libros y 5 kg de harina. | ok | En 1991 compraron 22 libros y 5 kilogramos de harina. | ok |
| 13 | El presupuesto subió a 2,5M €. | WRONG | El presupuesto subió a 2,5 EURB. | ok |
| 14 | El descuento del 10-15 % vale hasta el 31 de diciembre. | ok | El descuento del 10-15% vale hasta el 31 de diciembre. | ok |
| 15 | La temperatura bajó a −3 °C. | WRONG | La temperatura bajó a 3 grados. | ok |
| 16 | Corrió 42,195 km en 2 h 5 min. | WRONG | Corrió 42.095 kilómetros en 2H5 Minos, | ok |
| 17 | Ocurrió en el 3.º piso del edificio 21. | ok | ocurrió en el tres punto piso del edificio 21. | ok |
| 18 | La versión 2.10.3 salió el 5 de mayo. | ok | La versión 2.10.3 salió el 5 de mayo. | ok |
| 19 | El pedido 1045 por 1.500 € fue entregado. | ok | El pedido 1,045 por 1,500 euros fue entregado. | ok |
| 20 | El precio es 1.001 €, no 2.000 €. | ok | El precio es 1.001 euro, no 2.000 euro. | ok |
| 21 | Quedan menos de 1,5 millones de toneladas. | WRONG | Quedan menos de uno. La que quede. La quede. Quedan menos de uno. y y quede quede quede | ok |
| 22 | Velocidad 120 km/h, consumo 6,5 l. | ok | Velocidad 120 kilómetros par agar. Consumo 6,5 L. | ok |
| 23 | Solo 3 de cada 100 resultados fueron peores. | ok | Solo 3 de cada 100 resultados fueron peores. | ok |
| 24 | El préstamo es de 12.400,50 £ al 4,75 % durante 15 años. | WRONG | El préstamo es de 1,124 al 75% durante 15 años. | ok |
| 25 | Sacó 98,6 puntos de 100. | ok | Sacó 98,6 puntos de 100. | ok |
