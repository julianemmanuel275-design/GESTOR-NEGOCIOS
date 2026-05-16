import streamlit as st
import pandas as pd
import sqlite3
import os
from datetime import datetime
import urllib.parse

# --- CONEXIÓN A BASE DE DATOS MIGRADA ---
conn = sqlite3.connect('negocios_total.db', check_same_thread=False)
c = conn.cursor()

# 1. Tabla de registros financieros
c.execute('''CREATE TABLE IF NOT EXISTS registros_v2 
             (id INTEGER PRIMARY KEY, negocio TEXT, sub_categoria TEXT, cliente TEXT, fecha TEXT, 
              costo REAL, venta REAL, cantidad INTEGER, domicilio_prov REAL, domicilio_cliente REAL,
              pago_ayudantes REAL, ganancia_neta REAL, tipo_pago TEXT, valor_pagado REAL, valor_cuota REAL, 
              estado_pago TEXT, categoria_registro TEXT, fecha_entrega TEXT, ruta_foto_pedido TEXT)''')

# 2. Tabla de inventario y catálogo
c.execute('''CREATE TABLE IF NOT EXISTS inventario_v2 
             (id INTEGER PRIMARY KEY, negocio TEXT, sub_categoria TEXT, producto TEXT, precio_venta REAL, stock INTEGER, ruta_imagen TEXT)''')
conn.commit()

# Crear carpetas necesarias
for carpeta in ["imagenes_catalogo", "imagenes_pedidos"]:
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)

# --- FUNCIONES DE GUARDADO ---
def guardar_producto(negocio, sub_cat, producto, precio, stock, archivo_imagen):
    ruta_guardado = ""
    if archivo_imagen is not None:
        ruta_guardado = os.path.join("imagenes_catalogo", f"{negocio}_{sub_cat}_{producto}_{archivo_imagen.name}")
        with open(ruta_guardado, "wb") as f:
            f.write(archivo_imagen.getbuffer())
            
    c.execute("INSERT INTO inventario_v2 (negocio, sub_categoria, producto, precio_venta, stock, ruta_imagen) VALUES (?,?,?,?,?)",
              (negocio, sub_cat, producto, precio, stock, ruta_guardado))
    conn.commit()

# --- INTERFAZ CON ESTILOS Y COLORES ---
st.markdown("""
    <style>
    .titulo-mana { color: #FF4B4B; font-weight: bold; }
    .titulo-jyp { color: #00A3E0; font-weight: bold; }
    .titulo-lechona { color: #FF9900; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# --- BARRA LATERAL: SELECCIÓN DEL EMPRENDIMIENTO ---
st.sidebar.markdown("## 🏢 Selecciona el Negocio")
empresa = st.sidebar.selectbox("Negocio", ["🎁 Maná del Cielo", "🛍️ Variedades J.Y.P.", "🐷 Lechonas y más"])

sub_cat = "General"

# --- CONFIGURACIÓN DINÁMICA DE MENÚS ---
if empresa == "🎁 Maná del Cielo":
    st.sidebar.markdown("<h3 class='titulo-mana'>💝 Maná del Cielo</h3>", unsafe_allow_html=True)
    logo_file = st.sidebar.file_uploader("Cargar Logo de la Marca", type=["png", "jpg", "jpeg"], key="logo_mana")
    menu = st.sidebar.radio("Ir a:", ["📊 Cierre de Mes", "📝 Registrar Pedido", "📦 Catálogo e Inventario"])

elif empresa == "🛍️ Variedades J.Y.P.":
    st.sidebar.markdown("<h3 class='titulo-jyp'>👔 Variedades J.Y.P.</h3>", unsafe_allow_html=True)
    sub_cat = st.sidebar.selectbox("Línea de Producto:", ["Tenis", "Ropa y más", "Fragancias y más", "Tendidos y más"])
    menu = st.sidebar.radio("Ir a:", ["📊 Cierre de Mes e Historial", "📝 Registrar Venta o Pedido", "📋 Control de Clientes Deudores", "📦 Catálogo de Productos"])

elif empresa == "🐷 Lechonas y más":
    st.sidebar.markdown("<h3 class='titulo-lechona'>🍴 Lechonas y más</h3>", unsafe_allow_html=True)
    menu = st.sidebar.radio("Ir a:", ["📊 Control de Ventas Diarias", "📝 Registrar Venta del Día"])


# ==========================================
# 1. LÓGICA DE NEGOCIO: MANÁ DEL CIELO
# ==========================================
if empresa == "🎁 Maná del Cielo":
    col_t1, col_t2 = st.columns([3, 1])
    with col_t1:
        st.title("🎁 Maná del Cielo - Desayunos y Detalles")
    with col_t2:
        if logo_file:
            st.image(logo_file, width=90)

    if menu == "📊 Cierre de Mes":
        st.header("📊 Resumen Financiero Mensual")
        df = pd.read_sql(f"SELECT * FROM registros_v2 WHERE negocio='Maná del Cielo'", conn)
        if not df.empty:
            cant_total = df['cantidad'].sum()
            ingresos = (df['venta'] * df['cantidad']).sum() + df['domicilio_cliente'].sum()
            costos = (df['costo'] * df['cantidad']).sum()
            ayudantes = df['pago_ayudantes'].sum()
            ganancia_socios = df['ganancia_neta'].sum()

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Ingresos Totales", f"${ingresos:,.0f}")
            c2.metric("Inversión / Insumos", f"${costos:,.0f}")
            c3.metric("Fondo Ayudantes ($3.500 c/u)", f"${ayudantes:,.0f}")
            c4.metric("Ganancia Neta Socios", f"${ganancia_socios:,.0f}")

            st.subheader("👥 Repartición de Ganancias")
            st.success(f"**Pago Total Ayudantes (Liquidación):** ${ayudantes:,.0f} (Basado en {cant_total} unidades vendidas)")
            st.warning(f"**Socio 1 (Tú):** ${ganancia_socios/2:,.0f} | **Socio 2:** ${ganancia_socios/2:,.0f}")
            st.dataframe(df[['cliente', 'fecha', 'cantidad', 'costo', 'venta', 'ganancia_neta']])
        else:
            st.info("No hay registros este mes.")

    elif menu == "📝 Registrar Pedido":
        st.header("📝 Nuevo Pedido de Ancheta / Desayuno")
        with st.form("form_mana"):
            cliente = st.text_input("Nombre del Cliente")
            cantidad = st.number_input("Cantidad de Unidades", min_value=1, step=1)
            costo = st.number_input("Costo de elaboración por unidad ($)", min_value=0.0, step=1000.0)
            venta = st.number_input("Precio de Venta al público por unidad ($)", min_value=0.0, step=1000.0)
            domicilio = st.number_input("Valor del Domicilio cobrado al Cliente ($)", min_value=0.0, step=1000.0)
            
            if st.form_submit_button("Guardar Pedido"):
                pago_ayu = cantidad * 7000.0
                ganancia = ((venta - costo) * cantidad) - pago_ayu
                c.execute("INSERT INTO registros_v2 (negocio, sub_categoria, cliente, fecha, costo, venta, cantidad, domicilio_prov, domicilio_cliente, pago_ayudantes, ganancia_neta, tipo_pago, valor_pagado, valor_cuota, estado_pago, categoria_registro, fecha_entrega, ruta_foto_pedido) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          ("Maná del Cielo", "Anchetas", cliente, str(datetime.now().date()), costo, venta, cantidad, 0.0, domicilio, pago_ayu, ganancia, "Contado", (venta*cantidad)+domicilio, 0.0, "Pagado", "Venta", str(datetime.now().date()), ""))
                conn.commit()
                st.success("¡Pedido guardado con la liquidación de ayudantes calculada!")

    elif menu == "📦 Catálogo e Inventario":
        st.header("📦 Catálogo Visual de Anchetas y Desayunos")
        with st.form("form_inv_mana", clear_on_submit=True):
            nombre_prod = st.text_input("Nombre del Detalle (Ej: Anchetas  desayunos sorpresa )")
            precio_prod = st.number_input("Precio de Venta ($)", min_value=0.0, step=1000.0)
            stock_prod = st.number_input("Cantidad Base Disponible", min_value=0, step=1)
            archivo_foto = st.file_uploader("Subir foto del Detalle (JPG o PNG)", type=['jpg', 'png', 'jpeg'])
            
            if st.form_submit_button("Registrar en Catálogo"):
                if nombre_prod:
                    guardar_producto("Maná del Cielo", "Anchetas", nombre_prod, precio_prod, stock_prod, archivo_foto)
                    st.success(f"¡{nombre_prod} guardado en el catálogo de Maná del Cielo!")
                else: st.warning("Escribe el nombre del producto.")
        
        st.divider()
        st.subheader("📋 Vitrina Comercial - Maná del Cielo")
        df_inv = pd.read_sql("SELECT * FROM inventario_v2 WHERE negocio='Maná del Cielo'", conn)
        if not df_inv.empty:
            for index, row in df_inv.iterrows():
                with st.container():
                    col_img, col_info, col_accion = st.columns([1, 2, 1])
                    with col_img:
                        if row['ruta_imagen'] and os.path.exists(row['ruta_imagen']): st.image(row['ruta_imagen'], width=150)
                        else: st.warning("Sin foto")
                    with col_info:
                        st.markdown(f"### {row['producto']}")
                        st.markdown(f"**Precio:** ${row['precio_venta']:,.0f} COP")
                        st.markdown(f"**Stock:** {row['stock']} unidades")
                    with col_accion:
                        texto_ws = f"¡Hola! Mira esta opción hermosa de *Maná del Cielo* 💝:\n\n🌟 *{row['producto']}*\n💰 Precio: ${row['precio_venta']:,.0f} COP\n\n¿Te gustaría programar tu pedido? Escríbenos. 🎁"
                        url_whatsapp = f"https://wa.me/?text={urllib.parse.quote(texto_ws)}"
                        st.markdown(f'[@ Compartir por WhatsApp]({url_whatsapp})', unsafe_allow_html=True)
                    st.divider()


# ==========================================
# 2. LÓGICA DE NEGOCIO: VARIEDADES J.Y.P.
# ==========================================
elif empresa == "🛍️ Variedades J.Y.P.":
    st.title(f"🛍️ Variedades J.Y.P. - {sub_cat}")

    if menu == "📊 Cierre de Mes e Historial":
        st.header(f"📊 Cuentas Generales e Historial Visual de {sub_cat}")
        df = pd.read_sql(f"SELECT * FROM registros_v2 WHERE negocio='Variedades J.Y.P.' AND sub_categoria='{sub_cat}'", conn)
        if not df.empty:
            ingresos_totales = (df['venta'] * df['cantidad']).sum()
            costos_compras = (df['costo'] * df['cantidad']).sum()
            domis_proveedor = df['domicilio_prov'].sum()
            ganancia_limpia = df['ganancia_neta'].sum()

            c1, c2, c3 = st.columns(3)
            c1.metric("Valor Total en Ventas", f"${ingresos_totales:,.0f}")
            c2.metric("Inversión en Mercancía + Envío Prov", f"${costos_compras + domis_proveedor:,.0f}")
            c3.metric("Ganancia Neta Calculada", f"${ganancia_limpia:,.0f}")
            
            st.write("### 📝 Historial Detallado de Pedidos y Ventas")
            for index, row in df.iterrows():
                with st.container():
                    c_f, c_d = st.columns([1, 4])
                    with c_f:
                        if row['ruta_foto_pedido'] and os.path.exists(row['ruta_foto_pedido']):
                            st.image(row['ruta_foto_pedido'], width=100)
                        else:
                            st.caption("Sin foto de pedido")
                    with c_d:
                        st.markdown(f"**Cliente:** {row['cliente']} | **Cantidad:** {row['cantidad']} unds | **Estado:** {row['estado_pago']}")
                        st.markdown(f"📅 **F. Pedido:** {row['fecha']} | 📅 **F. Entrega:** {row['fecha_entrega']}")
                        st.markdown(f"💰 **Compra/Costo unitario:** ${row['costo']:,.0f} | **Venta unitaria:** ${row['venta']:,.0f} | 🚚 **Domi Prov:** ${row['domicilio_prov']:,.0f}")
                        st.info(f"💵 **Ganancia limpia obtenida en este pedido:** ${row['ganancia_neta']:,.0f}")
                    st.divider()
        else:
            st.info(f"No hay registros todavía en la sección de {sub_cat}.")

    elif menu == "📝 Registrar Venta o Pedido":
        st.header(f"📝 Registrar Pedido / Venta en {sub_cat}")
        with st.form("form_jyp"):
            cliente = st.text_input("Nombre del Cliente")
            cantidad = st.number_input("Cantidad de artículos pedidos", min_value=1, step=1, value=1)
            costo = st.number_input("Precio de COMPRA al proveedor (Costo unitario) ($)", min_value=0.0, step=1000.0)
            venta = st.number_input("Precio de VENTA al público (Unitario) ($)", min_value=0.0, step=1000.0)
            domi_prov = st.number_input("Gasto de Domicilio/Envío que te cobró el Proveedor por este pedido ($)", min_value=0.0, step=1000.0)
            
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                fecha_pedido = st.date_input("Fecha en que te hicieron el Pedido", datetime.now())
            with col_f2:
                fecha_entrega = st.date_input("Fecha estimada o real de Entrega", datetime.now())
            
            foto_pedido = st.file_uploader("Anexar Foto del Producto solicitado por el cliente", type=['jpg', 'png', 'jpeg'])
            
            st.markdown("### 💳 Modalidad de Pago")
            tipo_pago = st.selectbox("Forma de pago", ["Pago de Contado", "Crédito a 2 Cuotas", "Crédito a 3 Cuotas"])
            valor_abonado = st.number_input("¿Cuánto dinero está pagando hoy mismo? ($)", min_value=0.0, step=1000.0)
            
            if st.form_submit_button("Guardar Venta / Pedido"):
                total_venta_cliente = venta * cantidad
                ganancia_estimada = (total_venta_cliente - (costo * cantidad)) - domi_prov
                
                ruta_foto_p = ""
                if foto_pedido is not None:
                    ruta_foto_p = os.path.join("imagenes_pedidos", f"Pedido_{cliente}_{foto_pedido.name}")
                    with open(ruta_foto_p, "wb") as f:
                        f.write(foto_pedido.getbuffer())

                v_cuota = 0.0
                if "2 Cuotas" in tipo_pago:
                    v_cuota = (total_venta_cliente - valor_abonado) / 2
                    estado = "Debe"
                elif "3 Cuotas" in tipo_pago:
                    v_cuota = (total_venta_cliente - valor_abonado) / 3
                    estado = "Debe"
                else:
                    estado = "Pagado" if valor_abonado >= total_venta_cliente else "Debe"

                c.execute("INSERT INTO registros_v2 (negocio, sub_categoria, cliente, fecha, costo, venta, cantidad, domicilio_prov, domicilio_cliente, pago_ayudantes, ganancia_neta, tipo_pago, valor_pagado, valor_cuota, estado_pago, categoria_registro, fecha_entrega, ruta_foto_pedido) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          ("Variedades J.Y.P.", sub_cat, cliente, str(fecha_pedido), costo, venta, cantidad, domi_prov, 0.0, 0.0, ganancia_estimada, tipo_pago, valor_abonado, v_cuota, estado, "Venta", str(fecha_entrega), ruta_foto_p))
                conn.commit()
                st.success(f"¡Pedido guardado con éxito con su respectiva fotografía! Cuota: ${v_cuota:,.0f}")

    elif menu == "📋 Control de Clientes Deudores":
        st.header("📋 Cartera de Clientes (Cuentas por Cobrar)")
        df_deuda = pd.read_sql(f"SELECT id, cliente as 'Cliente', sub_categoria as 'Línea', tipo_pago as 'Modalidad', valor_pagado as 'Abonado ($)', valor_cuota as 'Valor Cuota ($)', estado_pago as 'Estado', ruta_foto_pedido FROM registros_v2 WHERE negocio='Variedades J.Y.P.' AND estado_pago='Debe'", conn)
        
        if not df_deuda.empty:
            st.error("⚠️ Listado de Clientes con saldo pendiente:")
            
            for index, row in df_deuda.iterrows():
                with st.container():
                    c_f, c_d = st.columns([1, 4])
                    with c_f:
                        if row['ruta_foto_pedido'] and os.path.exists(row['ruta_foto_pedido']): st.image(row['ruta_foto_pedido'], width=80)
                        else: st.caption("Sin foto")
                    with c_d:
                        st.markdown(f"👤 **Cliente:** {row['Cliente']} | 📂 **Línea:** {row['Línea']}")
                        st.markdown(f"💳 **Modalidad:** {row['Modalidad']} | 💵 **Abonado:** ${row['Abonado ($)']:,.0f} | 📉 **Valor Cuota:** ${row['Valor Cuota ($)']:,.0f}")
                    st.divider()
            
            st.subheader("🔄 Cambiar Estado a 'Ya Pagó'")
            id_pagado = st.selectbox("Selecciona el Cliente que terminó de pagar:", df_deuda['id'].tolist(), format_func=lambda x: df_deuda[df_deuda['id']==x]['Cliente'].values[0])
            if st.button("Marcar como Totalmente Pagado"):
                c.execute(f"UPDATE registros_v2 SET estado_pago='Pagado' WHERE id={id_pagado}")
                conn.commit()
                st.success("¡Cliente actualizado a estado PAGADO!")
                st.rerun()
        else:
            st.success("🎉 ¡Excelente! No tienes clientes deudores en este momento. Cartera al día.")

    elif menu == "📦 Catálogo de Productos":
        st.header(f"📦 Catálogo Visual: {sub_cat}")
        with st.form("form_inv_jyp", clear_on_submit=True):
            nombre_prod = st.text_input("Nombre de la Prenda o Artículo")
            precio_prod = st.number_input("Precio de Venta al Público ($)", min_value=0.0, step=1000.0)
            stock_prod = st.number_input("Cantidad en Stock", min_value=0, step=1)
            archivo_foto = st.file_uploader("Subir foto del Artículo", type=['jpg', 'png', 'jpeg'])
            
            if st.form_submit_button("Registrar en Catálogo"):
                if nombre_prod:
                    guardar_producto("Variedades J.Y.P.", sub_cat, nombre_prod, precio_prod, stock_prod, archivo_foto)
                    st.success(f"¡{nombre_prod} añadido a la vitrina de {sub_cat}!")
                else: st.warning("Escribe el nombre.")
        
        st.divider()
        df_inv = pd.read_sql(f"SELECT * FROM inventario_v2 WHERE negocio='Variedades J.Y.P.' AND sub_categoria='{sub_cat}'", conn)
        if not df_inv.empty:
            for index, row in df_inv.iterrows():
                with st.container():
                    col_img, col_info, col_accion = st.columns([1, 2, 1])
                    with col_img:
                        if row['ruta_imagen'] and os.path.exists(row['ruta_imagen']): st.image(row['ruta_imagen'], width=150)
                        else: st.warning("Sin foto")
                    with col_info:
                        st.markdown(f"### {row['producto']}")
                        st.markdown(f"**Precio:** ${row['precio_venta']:,.0f} COP")
                        st.markdown(f"**Disponibles:** {row['stock']} unds")
                    with col_accion:
                        texto_ws = f"¡Hola! Mira esto disponible en *Variedades J.Y.P.* 🛍️ ({sub_cat}):\n\n🌟 *{row['producto']}*\n💰 Precio: ${row['precio_venta']:,.0f} COP\n\n¿Te interesa estrenar? Escríbenos para apartarlo. 📦"
                        url_whatsapp = f"https://wa.me/?text={urllib.parse.quote(texto_ws)}"
                        st.markdown(f'[@ Compartir por WhatsApp]({url_whatsapp})', unsafe_allow_html=True)
                    st.divider()


# ==========================================
# 3. LÓGICA DE NEGOCIO: LECHONAS Y MÁS
# ==========================================
elif empresa == "🐷 Lechonas y más":
    st.title("🐷 Lechonas y más - Control Operativo")

    if menu == "📊 Control de Ventas Diarias":
        st.header("📊 Ingresos y Ganancias por Comida")
        df = pd.read_sql(f"SELECT * FROM registros_v2 WHERE negocio='Lechonas y más'", conn)
        if not df.empty:
            ventas_totales = (df['venta'] * df['cantidad']).sum()
            costo_compras = (df['costo'] * df['cantidad']).sum()
            domi_repartidor = df['domicilio_prov'].sum()
            ganancia_comida = (ventas_totales - costo_compras) - domi_repartidor

            c1, c2, c3 = st.columns(3)
            c1.metric("Venta Bruta Total", f"${ventas_totales:,.0f}")
            c2.metric("Gasto en Envío / Proveedor", f"${domi_repartidor:,.0f}")
            c3.metric("Ganancia Neta del Día", f"${ganancia_comida:,.0f}")
            st.dataframe(df[['cliente', 'fecha', 'cantidad', 'costo', 'venta', 'domicilio_prov', 'ganancia_neta']])
        else: st.info("No hay reportes de comida.")

    elif menu == "📝 Registrar Venta del Día":
        st.header("📝 Entrada de Ventas - Lechona y Postres")
        with st.form("form_lechona"):
            concepto = st.text_input("Producto / Evento (Ej: Porciones de Lechona)")
            cantidad = st.number_input("Cantidad Vendida", min_value=1, step=1)
            costo_compra = st.number_input("Precio de Compra (Costo unitario) ($)", min_value=0.0, step=500.0)
            precio_venta = st.number_input("Precio de Venta al público (Unitario) ($)", min_value=0.0, step=500.0)
            domi_vendedor = st.number_input("Costo del Domicilio total cobrado por el repartidor ($)", min_value=0.0, step=500.0)
            
            if st.form_submit_button("Guardar Venta Diaria"):
                ganancia_limpia = ((precio_venta - costo_compra) * cantidad) - domi_vendedor
                c.execute("INSERT INTO registros_v2 (negocio, sub_categoria, cliente, fecha, costo, venta, cantidad, domicilio_prov, domicilio_cliente, pago_ayudantes, ganancia_neta, tipo_pago, valor_pagado, valor_cuota, estado_pago, categoria_registro, fecha_entrega, ruta_foto_pedido) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          ("Lechonas y más", "Comida", concepto, str(datetime.now().date()), costo_compra, precio_venta, cantidad, domi_vendedor, 0.0, 0.0, ganancia_limpia, "Contado", precio_venta*cantidad, 0.0, "Pagado", "Venta", str(datetime.now().date()), ""))
                conn.commit()
                st.success(f"¡Venta guardada! Ganancia neta: ${ganancia_limpia:,.0f}")