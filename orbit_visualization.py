
import numpy as np
import plotly.graph_objects as go


def build_orbit_figure(config, orbital_phase_s):
    earth_radius = config.earth_radius_km
    orbit_radius = earth_radius + config.altitude_km
    inclination = np.radians(97.6)
    beta = np.radians(config.beta_angle_deg)

    normal = np.array([
        0.0,
        np.sin(inclination),
        np.cos(inclination)
    ])

    axis_x = np.array([1.0, 0.0, 0.0])
    axis_y = np.cross(normal, axis_x)
    axis_y = axis_y / np.linalg.norm(axis_y)

    sun_direction = np.cos(beta) * axis_x + np.sin(beta) * normal

    phase = np.linspace(0, 2 * np.pi, 240)

    orbit_points = (
        orbit_radius * np.cos(phase)[:, None] * axis_x
        + orbit_radius * np.sin(phase)[:, None] * axis_y
    )

    satellite_phase = (
        orbital_phase_s
        * np.sqrt(
            config.gravitational_parameter_km3_s2 / orbit_radius**3
        )
    )

    satellite_position = orbit_radius * (
        np.cos(satellite_phase) * axis_x
        + np.sin(satellite_phase) * axis_y
    )

    sphere_u = np.linspace(0, 2 * np.pi, 100)
    sphere_v = np.linspace(0, np.pi, 70)

    x = earth_radius * np.outer(np.cos(sphere_u), np.sin(sphere_v))
    y = earth_radius * np.outer(np.sin(sphere_u), np.sin(sphere_v))
    z = earth_radius * np.outer(np.ones_like(sphere_u), np.cos(sphere_v))

    surface_normals = np.stack(
        [x / earth_radius, y / earth_radius, z / earth_radius],
        axis=-1
    )

    illumination = np.sum(
        surface_normals * sun_direction,
        axis=-1
    )

    fig = go.Figure()

    fig.add_trace(go.Surface(
        x=x,
        y=y,
        z=z,
        surfacecolor=illumination,
        colorscale=[
            [0.0, "#07111F"],
            [0.42, "#123D69"],
            [0.55, "#1876A8"],
            [1.0, "#55C9F5"]
        ],
        cmin=-1,
        cmax=1,
        showscale=False,
        opacity=1.0,
        lighting={
            "ambient": 0.35,
            "diffuse": 0.85,
            "specular": 0.5,
            "roughness": 0.8
        },
        lightposition={
            "x": sun_direction[0] * 15000,
            "y": sun_direction[1] * 15000,
            "z": sun_direction[2] * 15000
        },
        hoverinfo="skip",
        name="Earth"
    ))

    fig.add_trace(go.Scatter3d(
        x=orbit_points[:, 0],
        y=orbit_points[:, 1],
        z=orbit_points[:, 2],
        mode="lines",
        line={"color": "#48C9F5", "width": 5},
        name="Satellite orbit"
    ))

    fig.add_trace(go.Scatter3d(
        x=[satellite_position[0]],
        y=[satellite_position[1]],
        z=[satellite_position[2]],
        mode="markers",
        marker={
            "size": 8,
            "color": "#FF922E",
            "symbol": "diamond",
            "line": {"color": "#FFFFFF", "width": 1}
        },
        name="Satellite"
    ))

    fig.add_trace(go.Scatter3d(
        x=[0, sun_direction[0] * orbit_radius * 2.2],
        y=[0, sun_direction[1] * orbit_radius * 2.2],
        z=[0, sun_direction[2] * orbit_radius * 2.2],
        mode="lines",
        line={"color": "#FFB347", "width": 5, "dash": "dash"},
        name="Sun direction"
    ))

    fig.update_layout(
        height=610,
        paper_bgcolor="#091727",
        plot_bgcolor="#091727",
        font={"color": "#D9EAF7", "family": "Arial"},
        margin={"l": 0, "r": 0, "t": 35, "b": 0},
        legend={
            "orientation": "h",
            "y": 1.03,
            "x": 0.02,
            "bgcolor": "rgba(9,23,39,0.6)"
        },
        scene={
            "bgcolor": "#091727",
            "aspectmode": "data",
            "xaxis": {"visible": False},
            "yaxis": {"visible": False},
            "zaxis": {"visible": False},
            "camera": {
                "eye": {"x": 1.65, "y": 1.65, "z": 1.05}
            }
        },
        title={
            "text": "EARTH ORBITAL ENVIRONMENT",
            "x": 0.03,
            "font": {"size": 15, "color": "#A9CDE8"}
        }
    )

    return fig
