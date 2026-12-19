phrases: 25
raw model reads the digits:      22/25
rules + model, first attempt:    24/25
rules + check + retry ladder:    25/25

| # | Phrase | Raw model | Heard without rules | With rules |
|---|---|---|---|---|
| 1 | The company made $2,345,678 in 2025. | ok | The company made $2,345,678 in 2025. | ok |
| 2 | The invoice for €17,849.35 has been paid. | ok | The invoice for 17,849 euros and 35 cents has been paid. | ok |
| 3 | The meeting is on 2027-03-04 at 17:45. | ok | The meeting is on 2027-03-04 at 17:45. | ok |
| 4 | Profit fell by −12.75% over the quarter. | ok | Profit fell by -12.75% over the quarter. | ok |
| 5 | Call the number +34 600 000 001. | WRONG | Call the number +34-60001 | WRONG |
| 6 | The recording started at 17:45:08. | ok | The recording started at 17:45:08. | ok |
| 7 | The dose is 0.025 mg per day. | ok | The dose is 0.025 mg per day. | ok |
| 8 | The batch number is 00084721. | ok | The batch number is 00084721. | ok |
| 9 | Revenue reached 999,999,999,999 dollars. | WRONG | Revenue reached 999,099 secles $999,999 | ok |
| 10 | More than 237,000 people came. | ok | more than 237,000 people came. | ok |
| 11 | The report is due by January 1, 2027. | ok | The report is due by January 1, 2027. | ok |
| 12 | In 1991 they bought 22 books and 5 kg of flour. | ok | In 1991 they bought 22 books and 5 kilograms of flour. | ok |
| 13 | The budget grew to $2.5M. | ok | the budget grew to $2.5 million. | ok |
| 14 | The discount of 10-15% is valid until December 31. | ok | The discount of 10-15% is valid until December 31st. | ok |
| 15 | The temperature dropped to −3 °C. | ok | The temperature dropped to minus three degrees Celsius. | ok |
| 16 | He ran 42.195 km in 2 h 5 min. | ok | He ran 42.195 kilometers in two hours five minutes. | ok |
| 17 | It happened on the 3rd floor of the 21st building. | ok | It happened on the third floor of the 21st building. | ok |
| 18 | Version 2.10.3 was released on May 5. | ok | Version 2.10.3 was released on May 5. | ok |
| 19 | Order 1045 for $1,500 was delivered. | ok | Order 1-0-4-5 for $1,500 was delivered. | ok |
| 20 | The price is $1,001, not $2,000. | ok | The price is $1,001, not $2,000. | ok |
| 21 | Less than 1.5 billion tons remain. | ok | Less than 1.5 billion tonnes remain. | ok |
| 22 | Speed 120 km/h, consumption 6.5 l. | ok | speed 120 kilometers per hour consumption 6.5 liters | ok |
| 23 | Only 3 out of 100 results were worse. | ok | Only 3 out of 100 results were worse. | ok |
| 24 | The loan is £12,400.50 at 4.75% for 15 years. | WRONG | The loan is £12,450 at 4.75% for 15 years. | ok |
| 25 | She scored 98.6 points out of 100. | ok | She scored 98.6 points out of 100. | ok |
