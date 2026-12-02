# QuickMart POS

A small Tkinter point-of-sale app. Run it with:

    python app.py

It starts with **sample data** (so you can click around before the database exists):

* admin / admin123 -> admin screen (sidebar: Dashboard, Users, Products, Sales)
* cashier / cashier123 -> cashier register

## How it is organised

    app.py            the window; swaps between login / admin / cashier
    config.py         colours, fonts, window size, and the DATABASE settings (host, name, user, password, pool size)
    sample_data.py    TEMPORARY stand-in for the database (see below)
    ui/               every screen. Nothing else in the project draws anything
        login.py        centered login card (no sidebar)
        admin.py        sidebar + the pages below
        cashier.py      register: products, current sale, receipt shown right there
        pages/          dashboard, users, products, sales (+ record_page.py: shared table + form layout)
        widgets.py, table.py, record_form.py   small reusable pieces
        message_area.py the message area (tk.Message): a message with OK, or a question with Yes / No
    database/  repository/  service/      EMPTY, they are yours to write

## Connecting your database

Every place in `ui/` that needs data has a `# DB needs: ...` comment saying which columns it wants.
All the UI talks to the data through one import line:

    import sample_data as data      # DB: replace with your own module

`sample_data.py` is the exact list of functions the UI calls (get_users, add_user, get_products,
save_sale, get_sales, ...), with what each one must return written in its docstring. Write functions
with the same names in `service/` (using `repository/` and `database/`), change the import line in
each file (login, cashier, and the five pages) to your module, then delete `sample_data.py`.

Rules the UI expects:

* Rows are dicts with the keys documented in `sample_data.py`. Money is `Decimal`, dates are `datetime`.
* When something cannot be done, raise `ValueError("a sentence the user can read")`. The screens show it
  in the message area. Turn database errors into these yourself (duplicate username, not enough stock, ...).
* `save_sale` must be ONE transaction: sale + lines + payment + stock update, all or nothing.
* "Delete" is a soft delete (`is_active = 0`) because old sales point at users and products.
* The login hint line in `ui/login.py` ("Demo logins ...") should be deleted when the database is connected.
