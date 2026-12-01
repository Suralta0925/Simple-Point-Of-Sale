# Simple Point Of Sale (QuickMart POS)

Tkinter + MariaDB desktop POS.

## 1. Set up MariaDB (once)
Log in to MariaDB as an admin (`sudo mariadb`) and create a user for the app:
```sql
CREATE USER 'quickmart'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON `quickmart%`.* TO 'quickmart'@'localhost';
```
(`quickmart%` also covers the throw-away databases the tests create.)
You do not need to create the database or tables: the app creates `quickmart` and builds the tables
from `src/database/posDB.sql` on first run.

## 2. Configure
Open **`src/config/db_config.py`** and fill in the block at the top:
```python
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_NAME = "quickmart"       # database name
DB_USER = "quickmart"       # username
DB_PASSWORD = ""            # password
POOL_SIZE = 5               # connections kept open (default 5, max 32)
```
Every value can also be set with an environment variable (`QUICKMART_DB_HOST`, `_PORT`, `_NAME`, `_USER`,
`_PASSWORD`, `_POOL_SIZE`), so the password does not have to be committed to git.

## 3. Run
```
pip install -r requirements.txt
python src/app.py
```
First login: `Cr4zyC0d3rz` / `Suralta123` (seeded by `posDB.sql`).
Tests (need the running MariaDB, they skip otherwise): `python -m unittest discover -s tests -v`

## How the code is organised
```
src/
  app.py          entry point + App (shared objects, navigation)
  config/         colours, sizes, fonts, settings, db_config (MariaDB login + pool size)
  core/           BaseScreen, ScreenManager, Session
  ui/             reusable widgets: RecordTable, RecordForm, MessageBox (inline yes/no), ImageStore...
  modules/        one folder per screen: auth/ admin/ cashier/
  service/        business rules (login, passwords, products) -> return ServiceResponse
  repository/     SQL only (use %s placeholders)
  models/         pydantic models (also validate form input)
  database/       Database class (connection pool + transactions), schema
  assets/images/  icons
```
Flow: **screen (modules) -> service -> repository -> database**. A screen never writes SQL.

`Database.transaction()` borrows one of the pooled connections, commits if the block succeeds, rolls
back if it raises, and always gives the connection back to the pool.

## Users and Products pages
Left: a table. Right: a details form.
* Click a row -> its details show in the form with **Edit** and **Delete**.
* Nothing selected (click empty space under the rows, press Esc, or press **New ...**) -> the form is
  empty and **Add** creates a new record, which then appears in the table.
* Saving and deleting ask "are you sure?" inline (`ui/message_box.py`, built on `tk.Message`).
* Delete is a soft delete (`is_active = 0`) so old sales keep their user/product.
