"""mut.py — MUT (capítulo 09) y parches de superficie (capítulos 08 y 37): sectores corporales, coordenadas radiales, normales y curvatura."""   # qué es
import numpy as np                                             # vectores y matrices

SECTORES = {c: 30.0 * i for i, c in enumerate("ABCDEFGHIJKL")} # A = 0° frontal … L = 330°, horario, θ positivo a la derecha


def a_rad(grados):                                             # grados → radianes (las funciones trigonométricas usan radianes)
    return np.deg2rad(grados)                                  # rad = grados·π/180


def radial_a_xyz(r, theta_deg, phi_deg=0.0):                   # (r, θ, φ) → (x, y, z), X adelante, Y izquierda, Z arriba
    th, ph = a_rad(theta_deg), a_rad(phi_deg)                  # convierte a radianes
    return np.array([r * np.cos(ph) * np.cos(th),              # x = r cos φ cos θ
                     -r * np.cos(ph) * np.sin(th),             # y = −r cos φ sin θ (θ positivo hacia la derecha)
                     r * np.sin(ph)])                          # z = r sin φ


def xyz_a_radial(p):                                           # (x, y, z) → (r, θ, φ): la vuelta, para la prueba GEO-02
    x, y, z = (float(v) for v in p)                            # separa las coordenadas
    r = float(np.sqrt(x * x + y * y + z * z))                  # distancia radial
    th = float(np.degrees(np.arctan2(-y, x))) % 360.0          # azimut horario, 0–360°
    ph = float(np.degrees(np.arcsin(z / r))) if r > 0 else 0.0 # elevación
    return r, th, ph                                           # devuelve los tres


def sector(theta_deg):                                         # qué sector A–L contiene un azimut (sin saltos raros)
    return "ABCDEFGHIJKL"[int(((theta_deg % 360.0) + 15.0) // 30.0) % 12]   # cada sector abarca ±15° de su centro


def objetivo_sector(letra, r, phi_deg=0.0):                    # orden «sector B, 0,65 m, 15°» → xyz en el marco B (cuerpo)
    return radial_a_xyz(r, SECTORES[letra], phi_deg)           # usa el azimut del sector


# ---------------------------------------------------------------- parches S(u, v)
def S(forma, prm, u, v):                                       # posición de un punto del parche
    if forma == "plano":                                       # S = o + u·a + v·b
        return np.asarray(prm["o"]) + u * np.asarray(prm["a"]) + v * np.asarray(prm["b"])   # combinación lineal
    if forma == "cilindro":                                    # S = (R cos u, R sin u, v)
        R = prm["R"]                                           # radio (m)
        return np.array([R * np.cos(u), R * np.sin(u), v])     # en el marco del objeto
    if forma == "esfera":                                      # S = (R sin v cos u, R sin v sin u, R cos v)
        R = prm["R"]                                           # radio (m)
        return np.array([R * np.sin(v) * np.cos(u), R * np.sin(v) * np.sin(u), R * np.cos(v)])   # en el marco del objeto
    raise ValueError(f"forma {forma}")                         # forma no soportada aquí


def normal(forma, prm, u, v, h=1e-6):                          # n = (S_u × S_v)/|S_u × S_v|
    Su = (S(forma, prm, u + h, v) - S(forma, prm, u - h, v)) / (2 * h)   # derivada respecto de u (diferencia central)
    Sv = (S(forma, prm, u, v + h) - S(forma, prm, u, v - h)) / (2 * h)   # derivada respecto de v
    n = np.cross(Su, Sv)                                       # producto cruz
    largo = np.linalg.norm(n)                                  # su largo
    if largo < 1e-12:                                          # vector nulo (polo de la esfera, parche degenerado)
        raise ValueError("normal indefinida: S_u × S_v es nulo")   # no se normaliza un vector nulo
    return n / largo                                           # normal unitaria


def curvaturas(forma, prm):                                    # curvaturas principales k1, k2 (1/m) de formas simples
    if forma == "plano":                                       # el plano no se curva
        return 0.0, 0.0                                        # k1 = k2 = 0
    if forma == "cilindro":                                    # circunferencia 1/R, a lo largo 0
        return 1.0 / prm["R"], 0.0                             # k1 = 1/R, k2 = 0
    if forma == "esfera":                                      # igual en todas direcciones
        return 1.0 / prm["R"], 1.0 / prm["R"]                  # k1 = k2 = 1/R
    raise ValueError(f"forma {forma}")                         # forma no soportada


def punto_en_parche(forma, prm, uc, vc, Ru, Rv, rho, alfa_deg, dominio=None):   # círculo local: (ρ, α) → punto del parche
    if not 0 <= rho <= 1:                                      # radio normalizado
        raise ValueError("rho debe estar entre 0 y 1")         # error explicado
    a = a_rad(alfa_deg)                                        # α en radianes
    u = uc + rho * Ru * np.cos(a)                              # u = uc + ρ·Ru·cos α
    v = vc + rho * Rv * np.sin(a)                              # v = vc + ρ·Rv·sin α
    if dominio and not (dominio[0] <= u <= dominio[1] and dominio[2] <= v <= dominio[3]):   # fuera del parche
        raise ValueError(f"(u, v) = ({u:.4f}, {v:.4f}) fuera del dominio del parche")   # se rechaza
    return {"u": float(u), "v": float(v), "punto": S(forma, prm, u, v),   # coordenadas locales y el punto
            "normal": normal(forma, prm, u, v), "curvaturas": curvaturas(forma, prm)}   # normal y curvaturas


# ---------------------------------------------------------------- transformaciones homogéneas
def T(R=np.eye(3), t=(0, 0, 0)):                               # matriz 4×4 a partir de rotación R y traslación t
    M = np.eye(4)                                              # parte de la identidad
    M[:3, :3] = R                                              # rotación
    M[:3, 3] = t                                               # traslación (m)
    return M                                                   # matriz homogénea


def rot_z(grados):                                             # rotación en torno a Z
    c, s = np.cos(a_rad(grados)), np.sin(a_rad(grados))        # coseno y seno
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])        # matriz 3×3


def aplicar(M, p):                                             # p_W = T · p (p en coordenadas homogéneas [x, y, z, 1])
    return (M @ np.append(np.asarray(p, float), 1.0))[:3]      # agrega el 1, multiplica y quita el 1


def retroproyectar(u, v, Z, fx, fy, cx, cy):                   # píxel + profundidad → punto en el marco C (capítulo 07)
    return np.array([(u - cx) * Z / fx, (v - cy) * Z / fy, Z]) # X = (u−cx)Z/fx; Y = (v−cy)Z/fy


# ---------------------------------------------------------------- color por distancia (capítulo 08)
BANDAS = [(0.25, "rojo"), (0.5, "naranja"), (1.0, "amarillo"), (2.0, "verde"), (3.0, "turquesa"), (5.0, "azul"), (float("inf"), "violeta")]   # m


def color_distancia(d_m):                                      # color de una arista según su distancia (configurable)
    for limite, color in BANDAS:                               # recorre las bandas
        if d_m < limite:                                       # cae en esta banda
            return color                                       # devuelve el color
    return BANDAS[-1][1]                                       # (no se llega aquí: la última banda es infinita)
