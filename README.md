# Simple Point Of Sale (QuickMart POS)

Tkinter + SQLite desktop POS.

## Run
```
pip install -r requirements.txt
python src/app.py
```
The database (`src/database/posDB.db`) is created from `posDB.sql` on first run.
Tests: `python -m unittest discover -s tests -v`

## How the code is organised
```
src/
  app.py          entry point + App (shared objects, navigation)
  config/         colours, sizes, fonts, settings (DEBUG_SKIP_LOGIN lives here)
  core/           BaseScreen, ScreenManager, Session
  ui/             reusable widgets + ImageStore (image cache)
  modules/        one folder per screen: auth/ admin/ cashier/
  service/        business rules (login, passwords) -> return ServiceResponse
  repository/     SQL only
  models/         pydantic models
  database/       Database class, schema
  assets/images/  icons
```
Flow: **screen (modules) -> service -> repository -> database**. A screen never writes SQL.
