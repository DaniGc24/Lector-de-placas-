import tkinter as tk
from tkinter import messagebox
import cv2
import pytesseract
from PIL import Image, ImageTk
from reportlab.pdfgen import canvas
import datetime
import os
import platform
import subprocess
import smtplib
from email.message import EmailMessage


USUARIO_CORRECTO = "Cardiel"
CONTRASENA_CORRECTA = "1234"


pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


ventana_activa = True
frame_actual = None
placas_guardadas = []
nombre_pdf_actual = None
contador_frames = 0


def es_borrosa(imagen):
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    var_laplacian = cv2.Laplacian(gris, cv2.CV_64F).var()
    return var_laplacian < 100

def agregar_placa():
    global frame_actual
    if frame_actual is None:
        return
    imagen = frame_actual.copy()
    if es_borrosa(imagen):
        messagebox.showwarning("Imagen Borrosa", "La imagen está borrosa. Intenta nuevamente.")
        return
    imagen_path = "placa_temp.png"
    cv2.imwrite(imagen_path, imagen)
    texto = pytesseract.image_to_string(Image.open(imagen_path)).strip()
    if texto:
        fecha = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        placas_guardadas.append(f"{texto} - {fecha}")
        actualizar_lista()
    else:
        messagebox.showinfo("OCR", "No se detectó texto en la imagen.")

def cargar_imagen():
    from tkinter import filedialog
    ruta = filedialog.askopenfilename(filetypes=[("Imágenes", "*.png;*.jpg;*.jpeg")])
    if not ruta:
        return
    texto = pytesseract.image_to_string(Image.open(ruta)).strip()
    if texto:
        fecha = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        placas_guardadas.append(f"{texto} - {fecha}")
        actualizar_lista()
        messagebox.showinfo("Imagen procesada", f"Texto detectado: {texto}")
    else:
        messagebox.showinfo("OCR", "No se detectó texto en la imagen.")

def eliminar_placa():
    try:
        index = int(entry_eliminar.get()) - 1
        if 0 <= index < len(placas_guardadas):
            del placas_guardadas[index]
            actualizar_lista()
            entry_eliminar.delete(0, tk.END)
        else:
            messagebox.showwarning("Índice inválido", "Ese número no corresponde a ninguna placa.")
    except ValueError:
        messagebox.showwarning("Entrada inválida", "Debes ingresar un número.")

def generar_pdf():
    global nombre_pdf_actual
    if not placas_guardadas:
        messagebox.showwarning("Sin placas", "No has agregado ninguna placa todavía.")
        return
    nombre_pdf_actual = f"placas_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    c = canvas.Canvas(nombre_pdf_actual)
    c.setFont("Helvetica", 16)
    c.drawString(100, 800, "Placas Capturadas:")
    y = 770
    for i, placa in enumerate(placas_guardadas, start=1):
        c.setFont("Helvetica", 14)
        c.drawString(100, y, f"{i}. {placa}")
        y -= 20
        if y < 50:
            c.showPage()
            y = 800
    c.save()
    messagebox.showinfo("PDF Generado", f"Se guardó:\n{nombre_pdf_actual}")

def enviar_pdf():
    if not nombre_pdf_actual or not os.path.exists(nombre_pdf_actual):
        messagebox.showwarning("PDF no encontrado", "Genera primero un PDF.")
        return
    destinatario = entry_correo.get().strip()
    if not destinatario:
        messagebox.showwarning("Falta destinatario", "Ingresa un correo de destino.")
        return
    remitente = "danielglz2001@gmail.com"
    password = "Galletita123"  # esta contraseña y usuario de remplazan por el que usara la app no olvidar tonto
    msg = EmailMessage()
    msg['Subject'] = 'Placas Capturadas'
    msg['From'] = remitente
    msg['To'] = destinatario
    msg.set_content("Adjunto archivo PDF con las placas capturadas.")
    with open(nombre_pdf_actual, 'rb') as f:
        msg.add_attachment(f.read(), maintype='application', subtype='pdf', filename=nombre_pdf_actual)
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(remitente, password)
            smtp.send_message(msg)
        messagebox.showinfo("Correo Enviado", f"PDF enviado a {destinatario}")
    except Exception as e:
        messagebox.showerror("Error al enviar", str(e))

def abrir_pdf():
    if nombre_pdf_actual and os.path.exists(nombre_pdf_actual):
        if platform.system() == "Windows":
            os.startfile(nombre_pdf_actual)
        elif platform.system() == "Darwin":
            subprocess.call(["open", nombre_pdf_actual])
        else:
            subprocess.call(["xdg-open", nombre_pdf_actual])
    else:
        messagebox.showwarning("Sin PDF", "No se ha generado ningún PDF aún.")

def actualizar_lista():
    texto_lista = "\n".join(f"{i+1}. {p}" for i, p in enumerate(placas_guardadas))
    lista_placas.set(texto_lista)

def mostrar_video():
    global cap, ventana_activa, frame_actual, contador_frames
    if not ventana_activa:
        return
    ret, frame = cap.read()
    if ret:
        frame_actual = frame
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        img = img.resize((400, 250))
        imgtk = ImageTk.PhotoImage(image=img)
        label_imagen.imgtk = imgtk
        label_imagen.configure(image=imgtk)
        contador_frames += 1
        if contador_frames % 15 == 0:
            temp_img = cv2.resize(frame, (300, 200))
            temp_path = "temp_ocr.png"
            cv2.imwrite(temp_path, temp_img)
            texto_vivo = pytesseract.image_to_string(Image.open(temp_path)).strip()
            texto_en_vivo.set(texto_vivo if texto_vivo else "(No detectado)")
    label_imagen.after(30, mostrar_video)

def cerrar_ventana():
    global ventana_activa
    ventana_activa = False
    if cap is not None:
        cap.release()
    ventana.destroy()

# Esto es del login no le muevas si no lo corrompes otra vez NO OLVIDAR tonto
def verificar_login():
    usuario = entry_usuario.get()
    contrasena = entry_contrasena.get()
    if usuario == USUARIO_CORRECTO and contrasena == CONTRASENA_CORRECTA:
        frame_login.destroy()
        iniciar_aplicacion()
    else:
        messagebox.showerror("Error", "Usuario o contraseña incorrectos")


def iniciar_aplicacion():
    global cap, label_imagen, entry_eliminar, entry_correo, lista_placas, texto_en_vivo
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    font_titulo = ("Helvetica", 16, "bold")
    font_normal = ("Helvetica", 11)
    bg_panel = "#ffffff"
    color_boton = "#007acc"
    color_boton_texto = "#ffffff"

    def crear_panel(titulo_texto):
        frame = tk.Frame(ventana, bg=bg_panel, bd=1, relief="solid", padx=10, pady=10)
        tk.Label(frame, text=titulo_texto, bg=bg_panel, font=font_titulo).pack(anchor="w")
        return frame

    panel_camara = crear_panel("📸 Vista en vivo de la cámara")
    label_imagen = tk.Label(panel_camara)
    label_imagen.pack(pady=10)
    tk.Label(panel_camara, text="Texto detectado en tiempo real:", bg=bg_panel, font=font_normal).pack(anchor="w")
    texto_en_vivo = tk.StringVar()
    tk.Label(panel_camara, textvariable=texto_en_vivo, bg=bg_panel, fg="blue", font=font_normal, wraplength=600).pack()
    panel_camara.pack(pady=10, fill="x", padx=20)

    panel_botones = crear_panel("🧭 Acciones")
    boton_frame = tk.Frame(panel_botones, bg=bg_panel)
    tk.Button(boton_frame, text="➕ Agregar Placa", font=font_normal, bg=color_boton, fg=color_boton_texto,
              command=agregar_placa, width=18).grid(row=0, column=0, padx=10, pady=5)
    tk.Button(boton_frame, text="📂 Cargar Imagen", font=font_normal, bg=color_boton, fg=color_boton_texto,
              command=cargar_imagen, width=18).grid(row=0, column=1, padx=10, pady=5)
    tk.Button(boton_frame, text="🧾 Generar PDF", font=font_normal, bg=color_boton, fg=color_boton_texto,
              command=generar_pdf, width=18).grid(row=0, column=2, padx=10, pady=5)
    tk.Button(boton_frame, text="📄 Ver PDF", font=font_normal, bg=color_boton, fg=color_boton_texto,
              command=abrir_pdf, width=18).grid(row=0, column=3, padx=10, pady=5)
    boton_frame.pack()
    panel_botones.pack(pady=10, fill="x", padx=20)

    panel_eliminar = crear_panel("❌ Eliminar placa específica")
    tk.Label(panel_eliminar, text="Número de placa a eliminar:", bg=bg_panel, font=font_normal).pack(side="left", padx=5)
    entry_eliminar = tk.Entry(panel_eliminar, font=font_normal, width=5)
    entry_eliminar.pack(side="left", padx=5)
    tk.Button(panel_eliminar, text="Eliminar", font=font_normal, command=eliminar_placa).pack(side="left", padx=10)
    panel_eliminar.pack(pady=10, fill="x", padx=20)

    panel_correo = crear_panel("📧 Enviar PDF por correo")
    tk.Label(panel_correo, text="Correo destino:", bg=bg_panel, font=font_normal).pack(side="left", padx=5)
    entry_correo = tk.Entry(panel_correo, font=font_normal, width=30)
    entry_correo.pack(side="left", padx=5)
    tk.Button(panel_correo, text="Enviar", font=font_normal, command=enviar_pdf).pack(side="left", padx=10)
    panel_correo.pack(pady=10, fill="x", padx=20)

    panel_lista = crear_panel("📝 Placas Capturadas")
    lista_placas = tk.StringVar()
    tk.Label(panel_lista, textvariable=lista_placas, font=("Courier", 11), bg=bg_panel, justify="left", wraplength=650).pack()
    panel_lista.pack(pady=10, fill="x", padx=20)

    mostrar_video()
    ventana.protocol("WM_DELETE_WINDOW", cerrar_ventana)


ventana = tk.Tk()
ventana.title("Login - Lector de Placas")
ventana.geometry("400x200")

frame_login = tk.Frame(ventana, padx=20, pady=20)
frame_login.pack(expand=True)

tk.Label(frame_login, text="Usuario:").grid(row=0, column=0, pady=5)
entry_usuario = tk.Entry(frame_login)
entry_usuario.grid(row=0, column=1, pady=5)

tk.Label(frame_login, text="Contraseña:").grid(row=1, column=0, pady=5)
entry_contrasena = tk.Entry(frame_login, show="*")
entry_contrasena.grid(row=1, column=1, pady=5)

tk.Button(frame_login, text="Ingresar", command=verificar_login).grid(row=2, column=0, columnspan=2, pady=10)

ventana.mainloop()
