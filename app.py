import time
from datetime import datetime, time as dt_time
import requests
import streamlit as st

st.set_page_config(page_title="AutoFish", page_icon="🐟", layout="centered")

# --- Estilos para replicar el boceto ---
st.markdown(
    """
    <style>
    .block-container {
        max-width: 540px;
        padding-top: 2.5rem;
    }
    .autofish-title {
        font-size: 2.6rem;
        font-weight: 500;
        margin-bottom: 1rem;
        color: #111;
    }
    .hora-box {
        display: inline-block;
        border: 2.5px solid #111;
        border-radius: 14px;
        padding: 6px 18px;
        font-size: 1.15rem;
        font-weight: 500;
        background-color: #fff;
        color: #111;
        margin-bottom: 0.4rem;
    }
    .reloj-grande {
        font-size: 4.5rem;
        font-weight: 500;
        line-height: 1.1;
        margin: 0.2rem 0 1.2rem 0;
        color: #111;
        font-variant-numeric: tabular-nums;
    }
    /* Botón Alimentar (izquierda - verde) */
    div[data-testid="column"]:nth-of-type(1) button {
        background-color: #9ef79e !important;
        color: #111 !important;
        border: 2.5px solid #111 !important;
        border-radius: 14px !important;
        height: 3.4rem !important;
        font-size: 1.1rem !important;
        font-weight: 500 !important;
        width: 100% !important;
    }
    div[data-testid="column"]:nth-of-type(1) button:hover {
        background-color: #82eb82 !important;
    }
    /* Botón Ignorar siguiente hora (derecha - rosado/rojo suave) */
    div[data-testid="column"]:nth-of-type(2) button {
        background-color: #f4a6a6 !important;
        color: #111 !important;
        border: 2.5px solid #111 !important;
        border-radius: 14px !important;
        height: 3.4rem !important;
        font-size: 1.05rem !important;
        font-weight: 500 !important;
        line-height: 1.15 !important;
        width: 100% !important;
    }
    div[data-testid="column"]:nth-of-type(2) button:hover {
        background-color: #eb8d8d !important;
    }
    /* Consola de avisos azul */
    .consola-box {
        background-color: #648bb8;
        border: 3px solid #111;
        color: #ffffff;
        padding: 16px 18px;
        min-height: 190px;
        margin-top: 1.2rem;
        font-family: 'Segoe UI', sans-serif;
        font-size: 1.05rem;
        line-height: 1.5;
    }
    .consola-line {
        margin-bottom: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Estado inicial ---
if "logs" not in st.session_state:
    st.session_state.logs = ["Aqui esta la consola de avisos!"]
if "ignorar_siguiente" not in st.session_state:
    st.session_state.ignorar_siguiente = False
if "leds" not in st.session_state:
    st.session_state.leds = {"LED1": False, "LED2": False, "LED3": False, "LED4": False}


def agregar_log(mensaje: str):
    hora = datetime.now().strftime("%H:%M:%S")
    if st.session_state.logs == ["Aqui esta la consola de avisos!"]:
        st.session_state.logs = []
    st.session_state.logs.append(f"[{hora}] {mensaje}")
    # Mantener los últimos 7 mensajes para no desbordar la caja
    st.session_state.logs = st.session_state.logs[-7:]


# --- Panel lateral discreto para pruebas y Wi-Fi ESP32 ---
with st.sidebar:
    st.subheader("Configuración Maqueta")
    modo_wifi = st.toggle("Enviar señal real por Wi-Fi a ESP32", value=False)
    esp32_ip = st.text_input("IP de la ESP32", value="http://192.168.1.50")
    simular_sin_comida = st.toggle("Simular depósito SIN comida (Sensor)", value=False)
    hora_programada = st.time_input("Cambiar hora de comida", value=dt_time(21, 0))
    if st.button("Limpiar consola"):
        st.session_state.logs = ["Aqui esta la consola de avisos!"]
        st.session_state.leds = {"LED1": False, "LED2": False, "LED3": False, "LED4": False}
        st.rerun()

# --- Interfaz principal (idéntica al boceto) ---
st.markdown('<div class="autofish-title">AutoFish</div>', unsafe_allow_html=True)

hora_str = hora_programada.strftime("%H:%M")
estado_skip = " (IGNORADA)" if st.session_state.ignorar_siguiente else ""
st.markdown(
    f'<div class="hora-box">Hora de comida: {hora_str}{estado_skip}</div>',
    unsafe_allow_html=True,
)

ahora_str = datetime.now().strftime("%H:%M")
st.markdown(f'<div class="reloj-grande">{ahora_str}</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2, gap="medium")
with col1:
    btn_alimentar = st.button("Alimentar")
with col2:
    btn_ignorar = st.button("Ignorar siguiente\nhora")

consola_placeholder = st.empty()
leds_placeholder = st.empty()


def renderizar_consola():
    lineas_html = "".join(
        f'<div class="consola-line">{linea}</div>' for linea in st.session_state.logs
    )
    consola_placeholder.markdown(
        f'<div class="consola-box">{lineas_html}</div>',
        unsafe_allow_html=True,
    )
    l = st.session_state.leds
    leds_placeholder.caption(
        f"Estado LEDs -> "
        f"LED1 (Sensor): {'🔵 ON' if l['LED1'] else '⚫ OFF'} | "
        f"LED2 (Sin comida): {'🔵 ON' if l['LED2'] else '⚫ OFF'} | "
        f"LED3 (Comida OK): {'🔵 ON' if l['LED3'] else '⚫ OFF'} | "
        f"LED4 (Motor giro): {'🔵 ON' if l['LED4'] else '⚫ OFF'}"
    )


# --- Lógica de botones ---
if btn_ignorar:
    st.session_state.ignorar_siguiente = not st.session_state.ignorar_siguiente
    if st.session_state.ignorar_siguiente:
        agregar_log(f"Se ignorará la siguiente comida programada ({hora_str}).")
    else:
        agregar_log(f"Comida programada ({hora_str}) reactivada.")

if btn_alimentar:
    # Apagar todo antes de iniciar ciclo
    st.session_state.leds = {"LED1": False, "LED2": False, "LED3": False, "LED4": False}

    if modo_wifi:
        # Cuando conectemos la ESP32, ella ejecuta la secuencia física y responde el resultado
        try:
            agregar_log("Enviando orden de alimentar a ESP32 por Wi-Fi...")
            renderizar_consola()
            resp = requests.post(f"{esp32_ip}/alimentar", timeout=8)
            data = resp.json()
            if data.get("hay_comida"):
                agregar_log("LED1: Chequeo OK -> LED3: Hay comida -> LED4: Cilindro girando.")
            else:
                agregar_log("LED1: Chequeo OK -> LED2: ¡ALERTA! No hay comida.")
        except Exception as e:
            agregar_log(f"Error de conexión Wi-Fi con ESP32: {e}")
    else:
        # Secuencia paso a paso visual en dashboard
        st.session_state.leds["LED1"] = True
        agregar_log("LED1 encendido: Chequeando si hay comida...")
        renderizar_consola()
        time.sleep(1.0)

        if simular_sin_comida:
            st.session_state.leds["LED2"] = True
            agregar_log("LED2 encendido: ¡No hay comida! Dispensado cancelado.")
            renderizar_consola()
            time.sleep(1.5)
            st.session_state.leds["LED1"] = False
        else:
            st.session_state.leds["LED3"] = True
            agregar_log("LED3 encendido: Hay comida disponible. Activando cilindro...")
            renderizar_consola()
            time.sleep(0.8)

            st.session_state.leds["LED4"] = True
            agregar_log("LED4 encendido: Motor del cilindro rotando...")
            renderizar_consola()
            time.sleep(1.5)

            # Finaliza el ciclo y apaga los LEDs activos
            st.session_state.leds = {"LED1": False, "LED2": False, "LED3": False, "LED4": False}
            agregar_log("Dispensado completado.")

renderizar_consola()