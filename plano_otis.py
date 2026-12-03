import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches

st.set_page_config(page_title="Replanteo OTIS", layout="centered")

# Reducir márgenes superiores para aprovechar toda la pantalla sin scroll
st.markdown("""
    <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 1rem; }
    </style>
""", unsafe_allow_html=True)

st.subheader("📐 Control de Plomadas por Planta (OTIS)")

# ==========================================
# 1. CONTROLES COMPACTOS EN UNA SOLA FILA
# ==========================================
col_p, col_tol = st.columns(2)
with col_p:
    num_plantas = st.number_input("Nº de Plantas", min_value=2, max_value=25, value=5, step=1)
with col_tol:
    tolerancia = st.number_input("Tolerancia Desplome (± mm)", min_value=5, max_value=50, value=15, step=5)

# Medidas teóricas de referencia (para detectar qué celda se sale de parámetro)
REF = {"A": 50, "B": 600, "C": 1570, "D": 50, "E": 200, "F": 1570}

# Datos iniciales exactos de tu hoja
datos_ejemplo = {
    5: list((50, 600, 1570, 50, 200, 1570)),
    4: list((60, 590, 1570, 50, 210, 1570)),
    3: list((30, 590, 1570, 35, 210, 1560)),
    2: list((40, 600, 1560, 35, 215, 1555)),
    1: list((50, 595, 1580, 50, 200, 1575)),
}

filas = []
for p in range(num_plantas, 0, -1):
    valores = datos_ejemplo[p] if p in datos_ejemplo else list((50, 600, 1570, 50, 200, 1570))
    filas.append([f"P{p}"] + valores)

df_inicial = pd.DataFrame(filas, columns=["Planta", "A", "B", "C", "D", "E", "F"])

# ==========================================
# 2. TABLA COMPACTA EDITABLE (SIN SCROLL)
# ==========================================
st.caption("✏️ Toca cualquier número para editarlo:")

cfg_col = st.column_config.NumberColumn(width="small", step=1, format="%d")
df_editado = st.data_editor(
    df_inicial,
    use_container_width=True,
    hide_index=True,
    height=(num_plantas + 1) * 36 + 8,  # Altura exacta para que no haya scroll vertical
    column_config={
        "Planta": st.column_config.TextColumn("Pta", width="small"),
        "A": cfg_col, "B": cfg_col, "C": cfg_col,
        "D": cfg_col, "E": cfg_col, "F": cfg_col,
    }
)

# ==========================================
# 3. DETECCIÓN EN ROJO DE MEDIDAS FUERA DE PARÁMETRO
# ==========================================
def resaltar_fuera_parametro(df):
    estilos = pd.DataFrame("", index=df.index, columns=df.columns)
    hay_fallos = False
    for col in ["A", "B", "C", "D", "E", "F"]:
        fuera = (df[col] - REF[col]).abs() > tolerancia
        if fuera.any():
            hay_fallos = True
        estilos.loc[fuera, col] = "background-color: #ffcccc; color: #990000; font-weight: bold;"
    return estilos, hay_fallos

estilos_tabla, hay_errores = resaltar_fuera_parametro(df_editado)

if hay_errores:
    st.error(f"⚠️ Hay cotas en ROJO que superan ±{tolerancia} mm respecto a referencia {list(REF.values())}")
    st.dataframe(
        df_editado.style.apply(lambda _: estilos_tabla, axis=None),
        use_container_width=True,
        hide_index=True,
        height=(num_plantas + 1) * 36 + 8
    )
else:
    st.success(f"✅ Todas las plantas están dentro de tolerancia (±{tolerancia} mm)")

# ==========================================
# 4. CROQUIS COMPACTO DE LA PLANTA SELECCIONADA
# ==========================================
planta_sel = st.selectbox("Ver croquis de planta:", df_editado["Planta"].tolist())
fila = df_editado[df_editado["Planta"] == planta_sel].iloc[0]
val_A, val_B, val_C = float(fila["A"]), float(fila["B"]), float(fila["C"])
val_D, val_E, val_F = float(fila["D"]), float(fila["E"]), float(fila["F"])

sep_plomadas = 800
ancho_total = val_B + sep_plomadas + val_E
fondo_max = max(val_C, val_F)

fig, ax = plt.subplots(figsize=(6.5, 4.5))
muro = 80

# Paredes y canto forjado
ax.add_patch(patches.Rectangle((-muro, -muro), ancho_total + 2*muro, muro, facecolor='#d9d9d9', edgecolor='black', lw=1.8))
ax.add_patch(patches.Rectangle((-muro, 0), muro, fondo_max + 220, facecolor='#d9d9d9', edgecolor='black', lw=1.8))
ax.add_patch(patches.Rectangle((ancho_total, 0), muro, fondo_max + 220, facecolor='#d9d9d9', edgecolor='black', lw=1.8))
ax.plot([-muro, ancho_total + muro], [fondo_max, fondo_max], color='black', lw=2)
ax.text(ancho_total + muro + 15, fondo_max, "FORJADO", va='center', fontsize=8.5, fontweight='bold')

# Líneas de plomada
x_izq, x_der = val_B, val_B + sep_plomadas
ax.plot([x_izq, x_izq], [0, fondo_max + val_A], color='#0055cc', lw=1.8)
ax.plot([x_der, x_der], [0, fondo_max + val_D], color='#0055cc', lw=1.8)
ax.plot(x_izq, fondo_max + val_A, marker='o', markersize=7, color='red')
ax.plot(x_der, fondo_max + val_D, marker='o', markersize=7, color='red')

# Etiquetas directas B, C, A y E, F, D
ax.text(x_izq/2, fondo_max - 140, f"B={int(val_B)}", ha='center', fontsize=9, fontweight='bold', color='green')
ax.text(x_izq + 30, fondo_max/2, f"C={int(val_C)}", va='center', fontsize=9, fontweight='bold', color='#0055cc')
ax.text(x_izq - 30, fondo_max + val_A/2 + 20, f"A={int(val_A)}", ha='right', fontsize=9, fontweight='bold', color='red')

ax.text(x_der + val_E/2, fondo_max - 140, f"E={int(val_E)}", ha='center', fontsize=9, fontweight='bold', color='green')
ax.text(x_der - 30, fondo_max/2, f"F={int(val_F)}", ha='right', fontsize=9, fontweight='bold', color='#0055cc')
ax.text(x_der + 30, fondo_max + val_D/2 + 20, f"D={int(val_D)}", ha='left', fontsize=9, fontweight='bold', color='red')

ax.set_xlim(-150, ancho_total + 320)
ax.set_ylim(fondo_max + 240, -140)
ax.set_aspect('equal')
ax.axis('off')
st.pyplot(fig)
