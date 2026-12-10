import time
import cv2
from gpiozero import AngularServo
from mfrc522 import SimpleMFRC22
from ultralytics import YOLO
import firebase_admin
from firebase_admin import credentials, firestore

PIN_SERVO = 16
CLASE_ID_ORGANICO = 1  # Ajusta según el índice de clase en tu modelo YOLO
ESPERA_CAPTURA_SEG = 2.0  # Pausa para colocar el residuo antes de capturar

servo = AngularServo(
    PIN_SERVO,
    min_angle=-90,
    max_angle=90,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025,
)
lector_rfid = SimpleMFRC22()

cred = credentials.Certificate("firebase_key.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

print("Cargando YOLO...")
modelo = YOLO("basura_modelo.pt")


def clasificar_imagen(frame):
    resultados = modelo(frame, imgsz=320, conf=0.5, verbose=False)
    if len(resultados) > 0 and len(resultados[0].boxes) > 0:
        clase_id = int(resultados[0].boxes.cls[0].item())
        return clase_id
    return None


def asignar_puntos_rfid(timeout=10.0):
    start_time = time.time()
    while time.time() - start_time < timeout:
        uid, texto = lector_rfid.read_no_block()
        if uid:
            doc_ref = db.collection("usuarios").document(str(uid))
            doc_ref.set(
                {
                    "puntos": firestore.Increment(1),
                    "ultima_actualizacion": firestore.SERVER_TIMESTAMP,
                },
                merge=True,
            )
            return uid
        time.sleep(0.1)
    return None


def accionar_mecanismo(es_organico):
    if es_organico:
        servo.angle = 90
    else:
        servo.angle = -90
    time.sleep(2)
    servo.angle = 0
    time.sleep(0.5)


def loop_principal(cap):
    servo.angle = 0
    while True:
        print("Preparando captura del residuo...")
        time.sleep(ESPERA_CAPTURA_SEG)

        # Limpia frames en búfer para obtener una lectura fresca de la cámara
        for _ in range(5):
            cap.read()

        ret, frame = cap.read()
        if ret:
            clase_detectada = clasificar_imagen(frame)
            if clase_detectada is not None:
                es_organico = clase_detectada == CLASE_ID_ORGANICO
                uid = asignar_puntos_rfid()
                if uid:
                    print(f"Puntos asignados al UID: {uid}")
                else:
                    print("No se detectó tarjeta/llavero RFID dentro del tiempo límite.")
                accionar_mecanismo(es_organico)
            else:
                print("No fue posible clasificar")
        else:
            print("No se pudo capturar imagen de la cámara.")

        time.sleep(0.2)


if __name__ == "__main__":
    cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
    try:
        if not cap.isOpened():
            raise RuntimeError("No se pudo abrir la cámara en el índice 0.")
        loop_principal(cap)
    except KeyboardInterrupt:
        print("Abortando")
    finally:
        cap.release()
        servo.detach()
        cv2.destroyAllWindows()
