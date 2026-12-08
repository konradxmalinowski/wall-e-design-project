"""KOMPAKT-7 - jedyne źródło wymiarów projektowych [mm].

Układ współrzędnych: X do przodu, Y w lewo, Z w górę.
Początek na osi symetrii, na poziomie podłoża.
Wymiary pochodne liczone są w build_model.py.
"""
from dataclasses import dataclass, field, asdict


@dataclass
class Body:
    L: float = 400.0            # długość (X)
    W: float = 350.0            # szerokość (Y)
    H: float = 380.0            # wysokość (Z)
    z0: float = 70.0            # prześwit spodu korpusu
    edge_r: float = 18.0        # zaokrąglenie krawędzi pionowych
    top_edge_r: float = 8.0     # zaokrąglenie krawędzi górnych
    groove_w: float = 1.0       # rowki podziału blach
    groove_d: float = 1.0
    chamber_depth: float = 150.0   # głębokość komory prasy od przodu
    chamber_w: float = 250.0
    chamber_h: float = 210.0
    chamber_z: float = 55.0        # dolna krawędź komory nad spodem korpusu
    hatch_t: float = 10.0
    hatch_overlap: float = 14.0
    hatch_open_deg: float = 28.0   # uchylenie klapy prasy
    ram_x: float = 92.0            # położenie płyty dociskowej od tyłu komory
    ram_t: float = 16.0
    rear_hatch_w: float = 200.0
    rear_hatch_h: float = 170.0
    rear_hatch_t: float = 6.0
    vent_w: float = 150.0
    vent_h: float = 110.0
    vent_slats: int = 9
    batt_segments: int = 8
    bolt_head_d: float = 9.0
    bolt_head_h: float = 4.0
    rivet_d: float = 6.0
    corner_plate_w: float = 46.0
    corner_plate_t: float = 4.0
    skirt_t: float = 5.0


@dataclass
class Track:
    y_center: float = 232.0     # oś gąsienicy od płaszczyzny symetrii
    width: float = 92.0         # szerokość ogniwa
    link_t: float = 8.0         # grubość płyty ogniwa
    grouser_h: float = 5.0      # ostroga na zewnątrz
    pitch_target: float = 24.0  # docelowa podziałka
    clearance: float = 0.5
    pin_r: float = 4.0
    horn_h: float = 8.0        # ząb prowadzący
    horn_w: float = 12.0
    horn_l: float = 12.0
    sprocket_x: float = -185.0
    sprocket_z: float = 122.0
    sprocket_rc: float = 50.0   # promień styku koła napędowego
    sprocket_teeth: int = 12
    idler_x: float = 185.0
    idler_z: float = 106.0
    idler_rc: float = 45.0
    road_x: tuple = (-128.0, -44.0, 44.0, 128.0)
    road_rc: float = 32.0
    roller_x: tuple = (-52.0, 52.0)
    roller_rc: float = 18.0
    wheel_w: float = 24.0       # szerokość pojedynczej tarczy koła
    wheel_gap: float = 30.0     # odstęp tarcz (przelot zęba prowadzącego)
    frame_t: float = 14.0       # grubość ramy centralnej
    axle_r: float = 8.0
    cover_t: float = 4.0        # boczna osłona zewnętrzna


@dataclass
class Head:
    base_r: float = 62.0
    base_h: float = 12.0
    turret_r: float = 48.0
    turret_h: float = 42.0
    mast_r: tuple = (32.0, 26.0, 20.0)
    mast_len: tuple = (120.0, 105.0, 95.0)
    mast_wall: float = 4.0
    mast_overlap: float = 25.0
    cam_y: float = 84.0         # rozstaw modułów od osi
    cam_r: float = 46.0
    cam_len: float = 120.0
    hood_len: float = 48.0
    hood_t: float = 3.0
    lens_rings: tuple = (40.0, 34.0, 28.0)
    lens_ring_len: float = 12.0
    bridge_w: float = 40.0
    bridge_h: float = 28.0
    tilt_deg: float = -6.0      # pochylenie głowicy


@dataclass
class Arm:
    shoulder_x: float = 95.0
    shoulder_z: float = 375.0
    shoulder_y_off: float = 36.0  # od ściany bocznej
    shoulder_r: float = 34.0
    shoulder_w: float = 48.0
    pitch_deg: float = -22.0      # opuszczenie ramienia
    beam_len: float = 300.0
    beam_w: float = 44.0
    beam_h: float = 52.0
    rail_w: float = 18.0
    rail_h: float = 10.0
    slider_l: float = 70.0
    slider_pos: float = 140.0
    wrist_r: float = 30.0
    wrist_len: float = 44.0
    palm_r: float = 38.0
    palm_t: float = 18.0
    finger_l1: float = 62.0
    finger_l2: float = 48.0
    finger_w: float = 16.0
    finger_t: float = 12.0
    finger_open_deg: float = 18.0
    finger_curl_deg: float = 22.0


@dataclass
class Antenna:
    x: float = -150.0
    y: float = -120.0
    base_r: float = 14.0
    spring_pitch: float = 6.0
    spring_turns: float = 7.0
    spring_r: float = 9.0
    wire_r: float = 1.6
    rod_r: float = 2.5
    rod_len: float = 260.0


@dataclass
class Params:
    name: str = "KOMPAKT-7"
    body: Body = field(default_factory=Body)
    track: Track = field(default_factory=Track)
    head: Head = field(default_factory=Head)
    arm: Arm = field(default_factory=Arm)
    antenna: Antenna = field(default_factory=Antenna)


P = Params()


def as_dict():
    return asdict(P)
