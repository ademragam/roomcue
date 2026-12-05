"""Minimaler Treiber fuer den Slamtec RPLIDAR C1 (Standard-Scan, 460800 Baud).

Absichtlich ohne Fremdbibliothek: nur pyserial. Liefert pro Umdrehung
drei numpy-Arrays (Winkel in Grad, Distanz in Metern, Qualitaet).
"""
import struct
import time

import numpy as np
import serial

SYNC = 0xA5
CMD_STOP = 0x25
CMD_RESET = 0x40
CMD_SCAN = 0x20
CMD_GET_INFO = 0x50
CMD_GET_HEALTH = 0x52

HEALTH_STATUS = {0: "OK", 1: "Warnung", 2: "Fehler"}


class LidarError(RuntimeError):
    pass


class RPLidarC1:
    def __init__(self, port="/dev/ttyUSB0", baudrate=460800, timeout=1.0):
        self.ser = serial.Serial(port, baudrate=baudrate, timeout=timeout)
        # Bei A1/A2-Adaptern schaltet DTR den Motor; beim C1 harmlos.
        self.ser.dtr = False
        self.stop()

    # --- Grundbefehle -------------------------------------------------
    def _send(self, cmd):
        self.ser.write(bytes([SYNC, cmd]))

    def _read_descriptor(self):
        d = self.ser.read(7)
        if len(d) != 7 or d[0] != 0xA5 or d[1] != 0x5A:
            raise LidarError(f"Ungueltige Antwort vom Lidar: {d.hex()}")
        size = struct.unpack("<I", d[2:6])[0] & 0x3FFFFFFF
        return size, d[6]

    def stop(self):
        self._send(CMD_STOP)
        time.sleep(0.05)
        self.ser.reset_input_buffer()

    def reset(self):
        self._send(CMD_RESET)
        time.sleep(1.0)
        self.ser.reset_input_buffer()

    def info(self):
        self._send(CMD_GET_INFO)
        size, _ = self._read_descriptor()
        raw = self.ser.read(size)
        return {
            "model": raw[0],
            "firmware": f"{raw[2]}.{raw[1]:02d}",
            "hardware": raw[3],
            "serial": raw[4:20].hex().upper(),
        }

    def health(self):
        self._send(CMD_GET_HEALTH)
        size, _ = self._read_descriptor()
        raw = self.ser.read(size)
        return HEALTH_STATUS.get(raw[0], str(raw[0])), struct.unpack("<H", raw[1:3])[0]

    # --- Scan ---------------------------------------------------------
    def iter_scans(self, min_points=50):
        """Endloser Generator: eine volle Umdrehung pro Ergebnis."""
        self.ser.reset_input_buffer()
        self._send(CMD_SCAN)
        size, _ = self._read_descriptor()
        if size != 5:
            raise LidarError(f"Unerwartete Paketgroesse {size}")

        angles, dists, quals = [], [], []
        buf = b""
        while True:
            buf += self.ser.read(max(5, self.ser.in_waiting))
            i = 0
            while len(buf) - i >= 5:
                b = buf[i:i + 5]
                start = b[0] & 0x1
                not_start = (b[0] >> 1) & 0x1
                check = b[1] & 0x1
                if start == not_start or check != 1:
                    i += 1  # aus dem Takt: ein Byte verwerfen und neu suchen
                    continue
                i += 5
                if start:
                    if angles and len(angles) >= min_points:
                        yield (np.asarray(angles), np.asarray(dists), np.asarray(quals))
                    angles, dists, quals = [], [], []
                elif not angles:
                    continue  # Erst ab dem Startmarker sammeln.
                angle = ((b[2] << 7) | (b[1] >> 1)) / 64.0
                dist = ((b[4] << 8) | b[3]) / 4000.0  # mm/4 -> m
                angles.append(angle % 360.0)
                dists.append(dist)
                quals.append(b[0] >> 2)
            buf = buf[i:]

    def close(self):
        try:
            self.stop()
        finally:
            self.ser.close()
