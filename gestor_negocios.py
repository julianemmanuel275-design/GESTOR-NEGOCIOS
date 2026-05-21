import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import datetime

# ==========================
# CONFIGURACIÓN INICIAL
# ==========================

st.set_page_config(page_title="Gestor de Negocios", layout="wide")

SERVICE_ACCOUNT_FILE = "gestor-negocios-streamlit-af60833e1526.json"
SPREADSHEET_NAME = "Base_Datos_Negocios"

# Hojas
INV_MANA_SHEET = "Inventario_Mana_del_cielo"
INV_VAR_SHEET = "Inventario_Variedades_JyP"
PED_MANA_SHEET = "Pedidos_Mana"
PED_VAR_SHEET = "Pedidos_Variedades"
PED_LECH_SHEET = "Pedidos_Lechonas"
CLIENTES_SHEET = "Clientes"

PAGO_POR_PRODUCTO_MANA = 7000
PAGO_POR_PRODUCTO_VAR = 0
PAGO_POR_PRODUCTO_LECH = 0

VAR_CATEGORIAS = ["Tenis", "Ropa y más", "Tendidos y más", "Fragancias y más"]

# ==========================
# TEMAS: LOGOS Y COLORES
# ==========================

THEME = {
    "Maná del Cielo": {
        "logo": "logo_mana.png",
        "primary": "#7EC8E3",
        "bg": "#FFF0F6",
        "accent": "#4A90E2"
    },
    "Variedades J&P": {
        "logo": "logo_variedades.png",
        "primary": "#1A3C8C",
        "bg": "#F5F7FF",
        "accent": "#F2C94C"
    },
    "Lechonas y más": {
        "logo": "logo_lechonas.png",
        "primary": "#D62828",
        "bg": "#FFF4E6",
        "accent": "#F77F00"
    }
}

SUB_LOGOS = {
    "Tenis": "logo_tenis.png",
    "Ropa y más": "logo_ropa.png",
    "Tendidos y más": "logo_tendidos.png",
    "Fragancias y más": "logo_fragancias.png"
}

def render_header(negocio, subcat=None):
    theme = THEME[negocio]
    logo_path = theme["logo"]
    bg = theme["bg"]
    primary = theme["primary"]
    accent = theme["accent"]

    if negocio == "Variedades J&P" and subcat is not None:
        logo_path = SUB_LOGOS.get(subcat, logo_path)

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(90deg, {bg}, #ffffff);
            border-radius: 16px;
            padding: 16px 24px;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 16px;
            border: 1px solid #e0e0e0;
        ">
            <div style="flex-shrink:0;">
                <img src="data:image/png;base64,{get_image_base64(logo_path)}"
                     style="height:72px; border-radius:12px; border:2px solid {accent}; object-fit:contain;" />
            </div>
            <div>
                <h1 style="margin:0; color:{primary}; font-size:26px; font-weight:800;">
                    {negocio if not subcat else f"{negocio} – {subcat}"}
                </h1>
                <p style="margin:4px 0 0; color:#555; font-size:14px;">
                    Panel de control, inventario y pedidos personalizados para tu negocio.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

import base64
from pathlib import Path

def get_image_base64(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
        return base64.b64encode(data).decode()
    except Exception:
        return ""

# ==========================
# CONEXIÓN GOOGLE SHEETS
# ==========================

def connect_to_sheets():
    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=scope
    )
    client = gspread.authorize(creds)
    return client

client = connect_to_sheets()

try:
    spreadsheet = client.open(SPREADSHEET_NAME)
except:
    spreadsheet = client.create(SPREADSHEET_NAME)
    spreadsheet.share(None, perm_type="anyone", role="writer")

def ensure_sheet(name, headers):
    try:
        sheet = spreadsheet.worksheet(name)
    except:
        sheet = spreadsheet.add_worksheet(title=name, rows="2000", cols="50")
        sheet.append_row(headers)
    return sheet

sheet_inv_mana = ensure_sheet(INV_MANA_SHEET, [
    "Nombre", "Categoría", "Cantidad", "Cantidad mínima",
    "Precio unitario", "Proveedor", "Fecha última compra", "Notas"
])

sheet_inv_var = ensure_sheet(INV_VAR_SHEET, [
    "Producto", "Categoría", "Precio", "Stock", "Foto_URL", "Notas"
])

sheet_ped_mana = ensure_sheet(PED_MANA_SHEET, [
    "Fecha pedido", "Cliente", "Dirección", "Producto",
    "Valor compra proveedor", "Valor venta cliente",
    "Ganancia", "Fecha entrega", "Medio de pago",
    "Abono inicial", "Estado", "Materiales usados", "Costo materiales"
])

sheet_ped_var = ensure_sheet(PED_VAR_SHEET, [
    "Fecha pedido", "Cliente", "Dirección", "Producto",
    "Categoría", "Valor venta cliente",
    "Ganancia", "Fecha entrega", "Medio de pago",
    "Abono inicial", "Estado", "Cantidad", "Precio unitario"
])

sheet_ped_lech = ensure_sheet(PED_LECH_SHEET, [
    "Fecha pedido", "Cliente", "Dirección", "Producto",
    "Valor venta cliente", "Ganancia",
    "Fecha entrega", "Medio de pago", "Abono inicial", "Estado"
])

sheet_cli = ensure_sheet(CLIENTES_SHEET, [
    "Cliente", "Negocio", "Producto", "Fecha pedido", "Fecha entrega",
    "Valor total", "Abonos", "Saldo", "Estado"
])

# ==========================
# FUNCIONES GENERALES
# ==========================

def cargar_inventario_mana():
    data = sheet_inv_mana.get_all_records()
    return pd.DataFrame(data)

def guardar_inventario_mana(df):
    sheet_inv_mana.clear()
    sheet_inv_mana.append_row([
        "Nombre", "Categoría", "Cantidad", "Cantidad mínima",
        "Precio unitario", "Proveedor", "Fecha última compra", "Notas"
    ])
    for _, row in df.iterrows():
        sheet_inv_mana.append_row(list(row.values))

def cargar_inventario_var():
    data = sheet_inv_var.get_all_records()
    return pd.DataFrame(data)

def guardar_inventario_var(df):
    sheet_inv_var.clear()
    sheet_inv_var.append_row([
        "Producto", "Categoría", "Precio", "Stock", "Foto_URL", "Notas"
    ])
    for _, row in df.iterrows():
        sheet_inv_var.append_row(list(row.values))

def cargar_pedidos(sheet):
    pedidos = sheet.get_all_records()
    if not pedidos:
        return pd.DataFrame()
    df = pd.DataFrame(pedidos)
    if "Fecha pedido" in df.columns:
        df["Fecha pedido"] = pd.to_datetime(df["Fecha pedido"], errors="coerce")
    for col in ["Valor compra proveedor", "Valor venta cliente", "Ganancia",
                "Costo materiales", "Cantidad", "Precio unitario"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df

def registrar_cliente(cliente, negocio, producto, fecha_pedido, fecha_entrega, valor_total, abonos, saldo, estado):
    sheet_cli.append_row([
        cliente, negocio, producto, str(fecha_pedido), str(fecha_entrega),
        valor_total, abonos, saldo, estado
    ])

# ==========================
# INTERFAZ PRINCIPAL
# ==========================

negocio = st.selectbox(
    "Selecciona el negocio:",
    ["Maná del Cielo", "Variedades J&P", "Lechonas y más"]
)

# ==========================
# MANÁ DEL CIELO
# ==========================

if negocio == "Maná del Cielo":
    render_header("Maná del Cielo")

    tab_inv, tab_ped, tab_dash = st.tabs([
        "📦 Inventario (materia prima)",
        "🧾 Pedidos",
        "📊 Dashboard"
    ])

    # INVENTARIO
    with tab_inv:
        st.subheader("Inventario de materia prima – Maná del Cielo")

        sub1, sub2, sub3 = st.tabs(["➕ Agregar insumo", "📋 Inventario", "⚠️ Necesito comprar"])

        with sub1:
            nombre = st.text_input("Nombre del insumo")
            categoria = st.selectbox("Categoría", ["Cajas", "Cintas", "Globos", "Dulces", "Peluches", "Decoración", "Empaques", "Accesorios"])
            cantidad = st.number_input("Cantidad disponible", min_value=0, step=1)
            cantidad_min = st.number_input("Cantidad mínima (alerta)", min_value=0, step=1)
            precio = st.number_input("Precio unitario", min_value=0.0, step=100.0)
            proveedor = st.text_input("Proveedor (opcional)")
            notas = st.text_area("Notas")

            if st.button("Guardar insumo", key="guardar_insumo_mana"):
                nueva_fila = {
                    "Nombre": nombre,
                    "Categoría": categoria,
                    "Cantidad": cantidad,
                    "Cantidad mínima": cantidad_min,
                    "Precio unitario": precio,
                    "Proveedor": proveedor,
                    "Fecha última compra": str(datetime.date.today()),
                    "Notas": notas
                }
                inv = cargar_inventario_mana()
                inv = pd.concat([inv, pd.DataFrame([nueva_fila])], ignore_index=True)
                guardar_inventario_mana(inv)
                st.success("Insumo agregado correctamente.")

        with sub2:
            inv = cargar_inventario_mana()
            st.markdown("### Inventario actual")
            if not inv.empty:
                st.dataframe(inv, use_container_width=True)

                st.markdown("#### Editar cantidades")
                insumos = inv["Nombre"].tolist()
                insumo_sel = st.selectbox("Selecciona un insumo", insumos)
                fila = inv[inv["Nombre"] == insumo_sel].index[0]
                nueva_cantidad = st.number_input(
                    "Nueva cantidad",
                    min_value=0,
                    step=1,
                    value=int(inv.at[fila, "Cantidad"])
                )

                if st.button("Actualizar cantidad", key="actualizar_cant_mana"):
                    inv.at[fila, "Cantidad"] = nueva_cantidad
                    guardar_inventario_mana(inv)
                    st.success("Cantidad actualizada.")
            else:
                st.info("No hay insumos registrados.")

        with sub3:
            inv = cargar_inventario_mana()
            st.markdown("### Insumos que necesitan reposición")
            if not inv.empty:
                inv["Cantidad"] = pd.to_numeric(inv["Cantidad"], errors="coerce").fillna(0)
                inv["Cantidad mínima"] = pd.to_numeric(inv["Cantidad mínima"], errors="coerce").fillna(0)
                faltantes = inv[inv["Cantidad"] <= inv["Cantidad mínima"]]
                if faltantes.empty:
                    st.success("Todo está en orden. No necesitas comprar nada.")
                else:
                    st.error("Estos insumos están por debajo del mínimo:")
                    st.dataframe(faltantes, use_container_width=True)
            else:
                st.info("No hay insumos registrados.")

    # PEDIDOS
    with tab_ped:
        st.subheader("Registrar y consultar pedidos – Maná del Cielo")

        sub_p1, sub_p2 = st.tabs(["➕ Registrar pedido", "📋 Pedidos registrados"])

        with sub_p1:
            fecha_pedido = st.date_input("Fecha del pedido", value=datetime.date.today(), key="fecha_ped_mana")
            cliente = st.text_input("Nombre del cliente", key="cliente_mana")
            direccion = st.text_input("Dirección del cliente", key="dir_mana")
            producto = st.text_input("Producto solicitado", key="prod_mana")

            valor_compra = st.number_input("Valor compra proveedor", min_value=0.0, step=100.0, key="compra_mana")
            valor_venta = st.number_input("Valor venta cliente", min_value=0.0, step=100.0, key="venta_mana")

            fecha_entrega = st.date_input("Fecha de entrega", key="entrega_mana")
            medio_pago = st.selectbox("Medio de pago", ["Contado", "2 cuotas", "3 cuotas"], key="medio_mana")
            abono_inicial = st.number_input("Abono inicial", min_value=0.0, step=100.0, key="abono_mana")

            estado = "Pendiente"

            st.markdown("### Materiales usados (se descontarán del inventario)")
            inv = cargar_inventario_mana()
            materiales_usados = {}

            if not inv.empty:
                for idx, row in inv.iterrows():
                    stock = int(pd.to_numeric(row["Cantidad"], errors="coerce"))
                    cantidad_usada = st.number_input(
                        f"{row['Nombre']} (stock: {stock})",
                        min_value=0, max_value=stock, step=1, key=f"mat_mana_{idx}"
                    )
                    if cantidad_usada > 0:
                        materiales_usados[row["Nombre"]] = cantidad_usada
            else:
                st.info("No hay inventario cargado. Primero registra insumos en la pestaña de Inventario.")

            if st.button("Guardar pedido", key="guardar_ped_mana"):
                if cliente.strip() == "" or producto.strip() == "":
                    st.error("Debes escribir el nombre del cliente y el producto.")
                else:
                    costo_materiales = 0
                    inv = cargar_inventario_mana()
                    for nombre_mat, cant in materiales_usados.items():
                        precio = float(inv[inv["Nombre"] == nombre_mat]["Precio unitario"].values[0])
                        costo_materiales += precio * cant

                    for nombre_mat, cant in materiales_usados.items():
                        idx = inv[inv["Nombre"] == nombre_mat].index[0]
                        inv.at[idx, "Cantidad"] = int(inv.at[idx, "Cantidad"]) - cant
                    guardar_inventario_mana(inv)

                    ganancia = valor_venta - (valor_compra + costo_materiales)

                    sheet_ped_mana.append_row([
                        str(fecha_pedido), cliente, direccion, producto,
                        valor_compra, valor_venta, ganancia,
                        str(fecha_entrega), medio_pago, abono_inicial,
                        estado, str(materiales_usados), costo_materiales
                    ])

                    saldo = valor_venta - abono_inicial
                    registrar_cliente(cliente, "Maná del Cielo", producto, fecha_pedido, fecha_entrega, valor_venta, abono_inicial, saldo, estado)

                    st.success("Pedido registrado y materiales descontados del inventario.")

        with sub_p2:
            df_ped = cargar_pedidos(sheet_ped_mana)
            st.markdown("### Pedidos registrados")
            if not df_ped.empty:
                st.dataframe(df_ped, use_container_width=True)
            else:
                st.info("No hay pedidos registrados.")

    # DASHBOARD
    with tab_dash:
        st.subheader("Dashboard – Maná del Cielo")

        df_ped = cargar_pedidos(sheet_ped_mana)
        if df_ped.empty:
            st.info("Aún no hay pedidos registrados para mostrar en el dashboard.")
        else:
            col_f1, col_f2, col_f3 = st.columns(3)
            with col_f1:
                años_disponibles = sorted(df_ped["Fecha pedido"].dt.year.dropna().unique().tolist())
                año_sel = st.selectbox("Año", años_disponibles, index=len(años_disponibles)-1, key="anio_mana")
            with col_f2:
                meses = {
                    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
                    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
                    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
                }
                mes_sel_num = st.selectbox("Mes", list(meses.keys()), format_func=lambda x: meses[x], key="mes_mana")
            with col_f3:
                ver_todo_anio = st.checkbox("Ver todo el año", value=False, key="todo_mana")

            df_filtro = df_ped[df_ped["Fecha pedido"].dt.year == año_sel]
            if not ver_todo_anio:
                df_filtro = df_filtro[df_filtro["Fecha pedido"].dt.month == mes_sel_num]

            if df_filtro.empty:
                st.warning("No hay pedidos para el filtro seleccionado.")
            else:
                ventas_totales = df_filtro["Valor venta cliente"].sum()
                egresos = (df_filtro["Valor compra proveedor"] + df_filtro["Costo materiales"]).sum()
                ganancia_total = df_filtro["Ganancia"].sum()
                productos_vendidos = len(df_filtro)

                total_colaboradores = productos_vendidos * PAGO_POR_PRODUCTO_MANA
                pago_por_colaborador = total_colaboradores / 2 if productos_vendidos > 0 else 0

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Ventas totales", f"${ventas_totales:,.0f}")
                c2.metric("Egresos (proveedor + materiales)", f"${egresos:,.0f}")
                c3.metric("Ganancia total", f"${ganancia_total:,.0f}")
                c4.metric("Productos vendidos", productos_vendidos)

                c5, c6 = st.columns(2)
                c5.metric("Total a pagar a colaboradores", f"${total_colaboradores:,.0f}")
                c6.metric("Pago por colaborador", f"${pago_por_colaborador:,.0f}")

                st.markdown("### Ventas por fecha")
                ventas_por_dia = df_filtro.groupby(df_filtro["Fecha pedido"].dt.date)["Valor venta cliente"].sum()
                st.bar_chart(ventas_por_dia)

                st.markdown("### Ganancia por pedido")
                st.dataframe(df_filtro[[
                    "Fecha pedido", "Cliente", "Producto",
                    "Valor compra proveedor", "Valor venta cliente",
                    "Costo materiales", "Ganancia"
                ]], use_container_width=True)

# ==========================
# VARIEDADES J&P
# ==========================

elif negocio == "Variedades J&P":
    subcat = st.selectbox("Selecciona la categoría:", VAR_CATEGORIAS)
    render_header("Variedades J&P", subcat=subcat)

    tab_inv, tab_ped, tab_dash = st.tabs([
        "📦 Inventario (productos con foto)",
        "🧾 Pedidos",
        "📊 Dashboard"
    ])

    # INVENTARIO
    with tab_inv:
        st.subheader(f"Inventario – {subcat}")

        sub1, sub2 = st.tabs(["➕ Agregar producto", "📋 Inventario"])

        with sub1:
            producto = st.text_input("Nombre del producto")
            categoria = st.selectbox("Categoría", VAR_CATEGORIAS, index=VAR_CATEGORIAS.index(subcat))
            precio = st.number_input("Precio de venta", min_value=0.0, step=100.0)
            stock = st.number_input("Stock disponible", min_value=0, step=1)
            foto_url = st.text_input("URL de la foto (opcional)")
            notas = st.text_area("Notas")

            if st.button("Guardar producto", key="guardar_prod_var"):
                nueva_fila = {
                    "Producto": producto,
                    "Categoría": categoria,
                    "Precio": precio,
                    "Stock": stock,
                    "Foto_URL": foto_url,
                    "Notas": notas
                }
                inv = cargar_inventario_var()
                inv = pd.concat([inv, pd.DataFrame([nueva_fila])], ignore_index=True)
                guardar_inventario_var(inv)
                st.success("Producto agregado correctamente.")

        with sub2:
            inv = cargar_inventario_var()
            inv_cat = inv[inv["Categoría"] == subcat] if not inv.empty else inv
            st.markdown(f"### Inventario actual – {subcat}")
            if not inv_cat.empty:
                st.dataframe(inv_cat, use_container_width=True)

                st.markdown("#### Editar stock")
                productos = inv_cat["Producto"].tolist()
                prod_sel = st.selectbox("Selecciona un producto", productos, key="prod_sel_var")
                fila = inv[inv["Producto"] == prod_sel].index[0]
                nuevo_stock = st.number_input(
                    "Nuevo stock",
                    min_value=0,
                    step=1,
                    value=int(inv.at[fila, "Stock"]),
                    key="nuevo_stock_var"
                )

                if st.button("Actualizar stock", key="actualizar_stock_var"):
                    inv.at[fila, "Stock"] = nuevo_stock
                    guardar_inventario_var(inv)
                    st.success("Stock actualizado.")
            else:
                st.info(f"No hay productos registrados en {subcat}.")

    # PEDIDOS
    with tab_ped:
        st.subheader(f"Registrar y consultar pedidos – Variedades J.&.P. / {subcat}")

        sub_p1, sub_p2 = st.tabs(["➕ Registrar pedido", "📋 Pedidos registrados"])

        with sub_p1:
            fecha_pedido = st.date_input("Fecha del pedido", value=datetime.date.today(), key="fecha_ped_var")
            cliente = st.text_input("Nombre del cliente", key="cliente_var")
            direccion = st.text_input("Dirección del cliente", key="dir_var")

            inv = cargar_inventario_var()
            inv_cat = inv[inv["Categoría"] == subcat] if not inv.empty else inv

            if not inv_cat.empty:
                prod_sel = st.selectbox("Producto", inv_cat["Producto"].tolist(), key="prod_ped_var")
                fila = inv_cat[inv_cat["Producto"] == prod_sel].index[0]
                precio_unit = float(inv_cat.loc[fila, "Precio"])
                stock_disp = int(inv_cat.loc[fila, "Stock"])
            else:
                prod_sel = ""
                precio_unit = 0
                stock_disp = 0
                st.info(f"No hay productos en {subcat}. Primero registra productos en Inventario.")

            cantidad = st.number_input("Cantidad", min_value=1, max_value=stock_disp if stock_disp > 0 else 1, step=1, key="cant_var")
            valor_venta = precio_unit * cantidad

            fecha_entrega = st.date_input("Fecha de entrega", key="entrega_var")
            medio_pago = st.selectbox("Medio de pago", ["Contado", "2 cuotas", "3 cuotas"], key="medio_var")
            abono_inicial = st.number_input("Abono inicial", min_value=0.0, step=100.0, key="abono_var")

            estado = "Pendiente"
            ganancia = valor_venta

            if st.button("Guardar pedido", key="guardar_ped_var"):
                if cliente.strip() == "" or prod_sel.strip() == "":
                    st.error("Debes escribir el nombre del cliente y seleccionar un producto.")
                else:
                    if stock_disp <= 0 or cantidad > stock_disp:
                        st.error("No hay suficiente stock para este producto.")
                    else:
                        inv.loc[fila, "Stock"] = stock_disp - cantidad
                        guardar_inventario_var(inv)

                        sheet_ped_var.append_row([
                            str(fecha_pedido), cliente, direccion, prod_sel,
                            subcat, valor_venta,
                            ganancia, str(fecha_entrega), medio_pago,
                            abono_inicial, estado, cantidad, precio_unit
                        ])

                        saldo = valor_venta - abono_inicial
                        registrar_cliente(cliente, f"Variedades J&P - {subcat}", prod_sel, fecha_pedido, fecha_entrega, valor_venta, abono_inicial, saldo, estado)

                        st.success("Pedido registrado y stock actualizado.")

        with sub_p2:
            df_ped = cargar_pedidos(sheet_ped_var)
            st.markdown(f"### Pedidos registrados – {subcat}")
            if not df_ped.empty:
                df_cat = df_ped[df_ped["Categoría"] == subcat]
                if not df_cat.empty:
                    st.dataframe(df_cat, use_container_width=True)
                else:
                    st.info(f"No hay pedidos registrados para {subcat}.")
            else:
                st.info("No hay pedidos registrados.")

    # DASHBOARD
    with tab_dash:
        st.subheader(f"Dashboard – Variedades J.&.P. / {subcat}")

        df_ped = cargar_pedidos(sheet_ped_var)
        if df_ped.empty:
            st.info("Aún no hay pedidos registrados para mostrar en el dashboard.")
        else:
            df_ped = df_ped[df_ped["Categoría"] == subcat]
            if df_ped.empty:
                st.info(f"No hay pedidos para {subcat}.")
            else:
                col_f1, col_f2, col_f3 = st.columns(3)
                with col_f1:
                    años_disponibles = sorted(df_ped["Fecha pedido"].dt.year.dropna().unique().tolist())
                    año_sel = st.selectbox("Año", años_disponibles, index=len(años_disponibles)-1, key="anio_var")
                with col_f2:
                    meses = {
                        1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
                        5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
                        9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
                    }
                    mes_sel_num = st.selectbox("Mes", list(meses.keys()), format_func=lambda x: meses[x], key="mes_var")
                with col_f3:
                    ver_todo_anio = st.checkbox("Ver todo el año", value=False, key="todo_var")

                df_filtro = df_ped[df_ped["Fecha pedido"].dt.year == año_sel]
                if not ver_todo_anio:
                    df_filtro = df_filtro[df_filtro["Fecha pedido"].dt.month == mes_sel_num]

                if df_filtro.empty:
                    st.warning("No hay pedidos para el filtro seleccionado.")
                else:
                    ventas_totales = df_filtro["Valor venta cliente"].sum()
                    ganancia_total = df_filtro["Ganancia"].sum()
                    productos_vendidos = df_filtro["Cantidad"].sum()

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Ventas totales", f"${ventas_totales:,.0f}")
                    c2.metric("Ganancia total", f"${ganancia_total:,.0f}")
                    c3.metric("Unidades vendidas", int(productos_vendidos))

                    st.markdown("### Ventas por fecha")
                    ventas_por_dia = df_filtro.groupby(df_filtro["Fecha pedido"].dt.date)["Valor venta cliente"].sum()
                    st.bar_chart(ventas_por_dia)

                    st.markdown("### Detalle de pedidos")
                    st.dataframe(df_filtro[[
                        "Fecha pedido", "Cliente", "Producto",
                        "Cantidad", "Precio unitario", "Valor venta cliente", "Ganancia"
                    ]], use_container_width=True)

# ==========================
# LECHONAS Y MÁS
# ==========================

elif negocio == "Lechonas y más":
    render_header("Lechonas y más")

    tab_ped, tab_dash = st.tabs([
        "🧾 Pedidos",
        "📊 Dashboard"
    ])

    with tab_ped:
        st.subheader("Registrar y consultar pedidos – Lechonas y más")

        sub_p1, sub_p2 = st.tabs(["➕ Registrar pedido", "📋 Pedidos registrados"])

        with sub_p1:
            fecha_pedido = st.date_input("Fecha del pedido", value=datetime.date.today(), key="fecha_ped_lech")
            cliente = st.text_input("Nombre del cliente", key="cliente_lech")
            direccion = st.text_input("Dirección del cliente", key="dir_lech")
            producto = st.text_input("Descripción del pedido (ej: lechona para 30 personas)", key="prod_lech")

            valor_venta = st.number_input("Valor venta cliente", min_value=0.0, step=1000.0, key="venta_lech")

            fecha_entrega = st.date_input("Fecha de entrega", key="entrega_lech")
            medio_pago = st.selectbox("Medio de pago", ["Contado", "2 cuotas", "3 cuotas"], key="medio_lech")
            abono_inicial = st.number_input("Abono inicial", min_value=0.0, step=1000.0, key="abono_lech")

            estado = "Pendiente"
            ganancia = valor_venta

            if st.button("Guardar pedido", key="guardar_ped_lech"):
                if cliente.strip() == "" or producto.strip() == "":
                    st.error("Debes escribir el nombre del cliente y el producto.")
                else:
                    sheet_ped_lech.append_row([
                        str(fecha_pedido), cliente, direccion, producto,
                        valor_venta, ganancia,
                        str(fecha_entrega), medio_pago, abono_inicial, estado
                    ])

                    saldo = valor_venta - abono_inicial
                    registrar_cliente(cliente, "Lechonas y más", producto, fecha_pedido, fecha_entrega, valor_venta, abono_inicial, saldo, estado)

                    st.success("Pedido registrado correctamente.")

        with sub_p2:
            df_ped = cargar_pedidos(sheet_ped_lech)
            st.markdown("### Pedidos registrados")
            if not df_ped.empty:
                st.dataframe(df_ped, use_container_width=True)
            else:
                st.info("No hay pedidos registrados.")

    with tab_dash:
        st.subheader("Dashboard – Lechonas y más")

        df_ped = cargar_pedidos(sheet_ped_lech)
        if df_ped.empty:
            st.info("Aún no hay pedidos registrados para mostrar en el dashboard.")
        else:
            col_f1, col_f2, col_f3 = st.columns(3)
            with col_f1:
                años_disponibles = sorted(df_ped["Fecha pedido"].dt.year.dropna().unique().tolist())
                año_sel = st.selectbox("Año", años_disponibles, index=len(años_disponibles)-1, key="anio_lech")
            with col_f2:
                meses = {
                    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
                    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
                    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
                }
                mes_sel_num = st.selectbox("Mes", list(meses.keys()), format_func=lambda x: meses[x], key="mes_lech")
            with col_f3:
                ver_todo_anio = st.checkbox("Ver todo el año", value=False, key="todo_lech")

            df_filtro = df_ped[df_ped["Fecha pedido"].dt.year == año_sel]
            if not ver_todo_anio:
                df_filtro = df_filtro[df_filtro["Fecha pedido"].dt.month == mes_sel_num]

            if df_filtro.empty:
                st.warning("No hay pedidos para el filtro seleccionado.")
            else:
                ventas_totales = df_filtro["Valor venta cliente"].sum()
                ganancia_total = df_filtro["Ganancia"].sum()
                pedidos = len(df_filtro)

                c1, c2, c3 = st.columns(3)
                c1.metric("Ventas totales", f"${ventas_totales:,.0f}")
                c2.metric("Ganancia total", f"${ganancia_total:,.0f}")
                c3.metric("Pedidos", pedidos)

                st.markdown("### Ventas por fecha")
                ventas_por_dia = df_filtro.groupby(df_filtro["Fecha pedido"].dt.date)["Valor venta cliente"].sum()
                st.bar_chart(ventas_por_dia)

                st.markdown("### Detalle de pedidos")
                st.dataframe(df_filtro[[
                    "Fecha pedido", "Cliente", "Producto",
                    "Valor venta cliente", "Ganancia", "Fecha entrega", "Estado"
                ]], use_container_width=True)
