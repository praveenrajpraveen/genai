import os
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation

import mysql.connector
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from mysql.connector import Error

load_dotenv()

st.set_page_config(
    page_title="E-Commerce Management System",
    page_icon="🛒",
    layout="wide",
)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "ecommerce_db"),
}

TABLES = [
    "customers", "categories", "suppliers", "products", "coupons",
    "orders", "order_items", "payments", "shipments", "reviews",
]


def get_connection():
    """Create a fresh MySQL connection."""
    return mysql.connector.connect(**DB_CONFIG)


def query_df(sql, params=None):
    conn = get_connection()
    try:
        return pd.read_sql(sql, conn, params=params)
    finally:
        conn.close()


def execute_sql(sql, params=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params or ())
        conn.commit()
        return cursor.rowcount
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def get_table_columns(table):
    """Return column metadata from MySQL."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(f"DESCRIBE `{table}`")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_primary_key(table):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(f"SHOW KEYS FROM `{table}` WHERE Key_name = 'PRIMARY'")
        result = cursor.fetchone()
        return result[4] if result else None
    finally:
        cursor.close()
        conn.close()


def get_foreign_keys(table):
    sql = """
        SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = %s
          AND TABLE_NAME = %s
          AND REFERENCED_TABLE_NAME IS NOT NULL
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, (DB_CONFIG["database"], table))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_fk_values(ref_table, ref_column):
    sql = f"SELECT `{ref_column}` FROM `{ref_table}` ORDER BY `{ref_column}`"
    df = query_df(sql)
    return df[ref_column].tolist() if not df.empty else []


def is_nullable(column):
    return column["Null"] == "YES"


def is_auto_increment(column):
    return "auto_increment" in (column.get("Extra") or "").lower()


def parse_value(column, widget_value):
    """Convert Streamlit widget values into values accepted by MySQL."""
    if widget_value is None:
        return None

    data_type = column["Type"].lower()
    if data_type.startswith(("int", "tinyint", "smallint", "mediumint", "bigint")):
        return int(widget_value)
    if any(x in data_type for x in ("decimal", "float", "double")):
        return Decimal(str(widget_value))
    if data_type == "date":
        return widget_value
    if "datetime" in data_type or "timestamp" in data_type:
        return datetime.combine(widget_value, time(12, 0))
    if data_type == "time":
        return widget_value.strftime("%H:%M:%S")
    if data_type.startswith(("char", "varchar", "text", "enum", "set")):
        return str(widget_value)
    return widget_value


def render_field(table, column, current_value=None, key_prefix="field"):
    """Create a suitable input for one database column."""
    name = column["Field"]
    data_type = column["Type"].lower()
    nullable = is_nullable(column)
    fk_map = {fk["COLUMN_NAME"]: fk for fk in get_foreign_keys(table)}
    widget_key = f"{key_prefix}_{table}_{name}"

    if name in fk_map:
        fk = fk_map[name]
        options = get_fk_values(fk["REFERENCED_TABLE_NAME"], fk["REFERENCED_COLUMN_NAME"])
        if nullable:
            options = [None] + options
        if current_value not in options:
            current_value = options[0] if options else None
        if not options:
            st.warning(
                f"No values exist in {fk['REFERENCED_TABLE_NAME']}. "
                f"Insert parent records first."
            )
            return None
        labels = ["NULL" if x is None else str(x) for x in options]
        selected_index = options.index(current_value) if current_value in options else 0
        selected = st.selectbox(name, options, index=selected_index,
                                format_func=lambda x: "NULL" if x is None else str(x),
                                key=widget_key)
        return selected

    if data_type == "date":
        default = current_value
        if isinstance(default, datetime):
            default = default.date()
        if not isinstance(default, date):
            default = date.today()
        value = st.date_input(name, value=default, key=widget_key)
        return value

    if "datetime" in data_type or "timestamp" in data_type:
        default = current_value
        if not isinstance(default, datetime):
            default = datetime.now().replace(microsecond=0)
        value = st.date_input(f"{name} (date)", value=default.date(), key=widget_key + "_date")
        return datetime.combine(value, default.time())

    if data_type.startswith(("int", "tinyint", "smallint", "mediumint", "bigint")):
        default = int(current_value) if current_value is not None else 0
        if name == "rating":
            return st.number_input(name, min_value=1, max_value=5,
                                   value=max(1, min(5, default)), step=1, key=widget_key)
        if name == "quantity" or name == "stock_quantity":
            return st.number_input(name, min_value=0, value=max(0, default),
                                   step=1, key=widget_key)
        if name == "is_active":
            return st.checkbox(name, value=bool(default), key=widget_key)
        return st.number_input(name, value=default, step=1, key=widget_key)

    if any(x in data_type for x in ("decimal", "float", "double")):
        try:
            default = float(current_value) if current_value is not None else 0.0
        except (ValueError, TypeError):
            default = 0.0
        return st.number_input(name, value=default, step=0.01, format="%.2f", key=widget_key)

    if data_type.startswith(("text", "mediumtext", "longtext")) or name in ("description", "comments"):
        return st.text_area(name, value="" if current_value is None else str(current_value),
                            key=widget_key)

    return st.text_input(name, value="" if current_value is None else str(current_value),
                         key=widget_key)


def show_dashboard():
    st.title("🛒 E-Commerce Management Dashboard")
    try:
        metrics = {}
        for label, table in [
            ("Customers", "customers"), ("Products", "products"),
            ("Orders", "orders"), ("Categories", "categories")
        ]:
            df = query_df(f"SELECT COUNT(*) AS total FROM `{table}`")
            metrics[label] = int(df.iloc[0]["total"])

        revenue_df = query_df(
            "SELECT COALESCE(SUM(total_amount), 0) AS revenue FROM orders "
            "WHERE order_status = 'Delivered'"
        )
        revenue = float(revenue_df.iloc[0]["revenue"])

        c1, c2, c3, c4, c5 = st.columns(5)
        for col, label, value in zip(
            [c1, c2, c3, c4, c5],
            ["Customers", "Products", "Orders", "Categories", "Delivered Revenue"],
            [metrics["Customers"], metrics["Products"], metrics["Orders"],
             metrics["Categories"], f"₹{revenue:,.2f}"]
        ):
            col.metric(label, value)

        left, right = st.columns(2)
        with left:
            st.subheader("Orders by status")
            status_df = query_df(
                "SELECT order_status, COUNT(*) AS order_count "
                "FROM orders GROUP BY order_status ORDER BY order_count DESC"
            )
            if not status_df.empty:
                st.bar_chart(status_df.set_index("order_status"))
        with right:
            st.subheader("Products by category")
            category_df = query_df("""
                SELECT c.category_name, COUNT(p.product_id) AS product_count
                FROM categories c
                LEFT JOIN products p ON p.category_id = c.category_id
                GROUP BY c.category_id, c.category_name
                ORDER BY product_count DESC
            """)
            if not category_df.empty:
                st.bar_chart(category_df.set_index("category_name"))

        st.subheader("Recent orders")
        recent = query_df("""
            SELECT o.order_id, CONCAT(c.first_name, ' ', c.last_name) AS customer,
                   o.order_date, o.order_status, o.total_amount
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            ORDER BY o.order_date DESC
            LIMIT 10
        """)
        st.dataframe(recent, use_container_width=True, hide_index=True)
    except Error as e:
        st.error(f"Could not load dashboard: {e}")


def table_management(table):
    st.title(f"Manage {table.replace('_', ' ').title()}")
    columns = get_table_columns(table)
    pk = get_primary_key(table)
    fk_list = get_foreign_keys(table)
    fk_cols = {x["COLUMN_NAME"] for x in fk_list}

    view_tab, add_tab, update_tab, delete_tab = st.tabs(
        ["View records", "Add record", "Update record", "Delete record"]
    )

    with view_tab:
        st.subheader(f"All records in {table}")
        df = query_df(f"SELECT * FROM `{table}` ORDER BY `{pk}`")
        st.caption(f"{len(df)} record(s)")
        st.dataframe(df, use_container_width=True, hide_index=True)

    with add_tab:
        st.subheader("Add a new record")
        with st.form(f"add_form_{table}"):
            values = {}
            for col in columns:
                if is_auto_increment(col):
                    continue
                values[col["Field"]] = render_field(
                    table, col, None, key_prefix="add"
                )
            submitted = st.form_submit_button("Save record", type="primary")
        if submitted:
            try:
                fields = list(values.keys())
                params = [parse_value(next(c for c in columns if c["Field"] == f), v)
                          for f, v in values.items()]
                sql = (
                    f"INSERT INTO `{table}` ({', '.join(f'`{f}`' for f in fields)}) "
                    f"VALUES ({', '.join(['%s'] * len(fields))})"
                )
                execute_sql(sql, params)
                st.success("Record inserted successfully.")
                st.rerun()
            except Exception as e:
                st.error(f"Insert failed: {e}")

    with update_tab:
        st.subheader("Update an existing record")
        if not pk:
            st.warning("This table has no primary key; update is disabled.")
        else:
            all_rows = query_df(f"SELECT * FROM `{table}` ORDER BY `{pk}`")
            if all_rows.empty:
                st.info("No records available to update.")
            else:
                chosen_pk = st.selectbox(
                    f"Select {pk}",
                    all_rows[pk].tolist(),
                    key=f"update_select_{table}"
                )
                row = all_rows.loc[all_rows[pk] == chosen_pk].iloc[0].to_dict()
                with st.form(f"update_form_{table}"):
                    new_values = {}
                    for col in columns:
                        field = col["Field"]
                        if field == pk or is_auto_increment(col):
                            continue
                        current = row.get(field)
                        if pd.isna(current):
                            current = None
                        new_values[field] = render_field(
                            table, col, current, key_prefix="update"
                        )
                    submitted = st.form_submit_button("Update record", type="primary")
                if submitted:
                    try:
                        assignments = ", ".join(f"`{f}` = %s" for f in new_values)
                        params = [
                            parse_value(next(c for c in columns if c["Field"] == f), v)
                            for f, v in new_values.items()
                        ]
                        params.append(chosen_pk)
                        execute_sql(
                            f"UPDATE `{table}` SET {assignments} WHERE `{pk}` = %s",
                            params
                        )
                        st.success("Record updated successfully.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Update failed: {e}")

    with delete_tab:
        st.subheader("Delete a record")
        if not pk:
            st.warning("This table has no primary key; delete is disabled.")
        else:
            all_rows = query_df(f"SELECT * FROM `{table}` ORDER BY `{pk}`")
            if all_rows.empty:
                st.info("No records available to delete.")
            else:
                chosen_pk = st.selectbox(
                    f"Select {pk} to delete",
                    all_rows[pk].tolist(),
                    key=f"delete_select_{table}"
                )
                st.warning(
                    "Deleting a parent record may be blocked if other tables refer to it."
                )
                confirm = st.checkbox(
                    f"I confirm that I want to delete {pk} = {chosen_pk}",
                    key=f"delete_confirm_{table}"
                )
                if st.button("Delete selected record", type="primary",
                             disabled=not confirm, key=f"delete_button_{table}"):
                    try:
                        execute_sql(
                            f"DELETE FROM `{table}` WHERE `{pk}` = %s", (chosen_pk,)
                        )
                        st.success("Record deleted successfully.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Delete failed: {e}")


def main():
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Choose a page",
        ["Dashboard"] + [x.replace("_", " ").title() for x in TABLES]
    )

    st.sidebar.divider()
    st.sidebar.caption("Connected database")
    st.sidebar.code(DB_CONFIG["database"])

    try:
        conn = get_connection()
        conn.close()
        st.sidebar.success("MySQL connected")
    except Error as e:
        st.error("Unable to connect to MySQL.")
        st.code(str(e))
        st.info(
            "Check that MySQL Server is running, ecommerce_db exists, and the "
            "DB_HOST, DB_PORT, DB_USER and DB_PASSWORD values are correct in .env."
        )
        st.stop()

    if page == "Dashboard":
        show_dashboard()
    else:
        table = page.lower().replace(" ", "_")
        table_management(table)


if __name__ == "__main__":
    main()
