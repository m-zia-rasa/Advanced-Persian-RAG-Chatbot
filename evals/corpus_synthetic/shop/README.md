# Synthetic corpus: "بازار آنلاین نمونه" (sample online shop)

Fictional Afghan online shop used as the first test tenant. **Everything here is invented** (names, prices, phone numbers, addresses); each document says so in its footer/header.

| Folder | File | Notes |
|---|---|---|
| DOCX | shipping_policy.docx | table, numbered list, Persian digits, effective 1 قوس 1405 |
| DOCX | returns_and_warranty.docx | table, bullets, Western digits, effective 1 قوس 1405 |
| PDF | price_list.pdf | table with SKU codes, Persian digits, digital (not scanned) PDF |
| PDF | terms_of_service.pdf | table, Western digits, digital PDF |
| TXT | faq.txt | Q&A format, last updated 1 ثور 1405 (OLDER than the policies) |
| TXT | about_contact.txt | contact details, Persian digits |

`FACTS.md` lists every fact and the deliberate test traps (used to write the evaluation set in step 0.4).
These files mirror the folder convention `DOCX/ PDF/ TXT/`. Real customer documents never go in this repository.
