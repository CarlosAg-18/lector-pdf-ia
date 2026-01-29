import streamlit as st
import io
from pdf2image import convert_from_path
from google.cloud import vision
from google.oauth2 import service_account

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Buscador AI de Contratos", page_icon="🔍")

st.title("🔍 Buscador Inteligente en Documentos Escaneados")
st.markdown("Sube un PDF (imagen/escaneado) y encuentra texto usando la IA de Google Vision.")

# --- FUNCIÓN PARA CARGAR CREDENCIALES ---
# Esto lee los secretos de la nube de Streamlit de forma segura
def obtener_cliente_vision():
    try:
        # Convertimos el objeto de secretos a un diccionario normal
        info_cuenta = dict(st.secrets["gcp_service_account"])
        credenciales = service_account.Credentials.from_service_account_info(info_cuenta)
        client = vision.ImageAnnotatorClient(credentials=credenciales)
        return client
    except Exception as e:
        st.error("Error cargando credenciales. Asegúrate de configurar los 'Secrets' en Streamlit.")
        st.error(e)
        return None

# --- INTERFAZ DE USUARIO ---
archivo_pdf = st.file_uploader("Sube tu archivo PDF aquí", type=['pdf'])
palabra_a_buscar = st.text_input("Palabra clave a buscar (Ej: Clausula, Pago, Fecha):")

if st.button("Analizar Documento"):
    if not archivo_pdf or not palabra_a_buscar:
        st.warning("Por favor sube un archivo y escribe una palabra.")
    else:
        client = obtener_cliente_vision()
        
        if client:
            with st.spinner('La IA está leyendo el documento... 🤖'):
                # Guardar temporalmente el PDF subido
                with open("temp.pdf", "wb") as f:
                    f.write(archivo_pdf.getbuffer())
                
                try:
                    # Convertir PDF a imágenes
                    paginas = convert_from_path("temp.pdf")
                    encontrados = []
                    
                    barra = st.progress(0)
                    
                    for i, pagina in enumerate(paginas):
                        # Actualizar barra de progreso
                        barra.progress((i + 1) / len(paginas))
                        
                        # Preparar imagen para Google
                        img_byte_arr = io.BytesIO()
                        pagina.save(img_byte_arr, format='JPEG')
                        content = img_byte_arr.getvalue()
                        
                        image = vision.Image(content=content)
                        
                        # Llamada a la API
                        response = client.text_detection(image=image)
                        texts = response.text_annotations
                        
                        if texts:
                            texto_completo = texts[0].description.lower()
                            if palabra_a_buscar.lower() in texto_completo:
                                encontrados.append(i + 1)
                                
                    # RESULTADOS
                    st.success("¡Análisis completado!")
                    if encontrados:
                        st.balloons()
                        st.write(f"### ✅ La palabra '{palabra_a_buscar}' se encontró en las páginas: {encontrados}")
                        
                        # Mostrar imágenes de las páginas encontradas
                        with st.expander("Ver evidencia visual"):
                            for pag in encontrados:
                                st.image(paginas[pag-1], caption=f"Página {pag}", use_column_width=True)
                    else:
                        st.error(f"La palabra '{palabra_a_buscar}' no aparece en el documento.")
                        
                except Exception as e:
                    st.error(f"Ocurrió un error procesando el PDF: {e}")