import numpy as np
import rasterio
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import plotly.graph_objects as go


def export_visuals(
    existing_path: str,
    proposed_path: str,
    diff_path: str,
    summary: dict,
    pad_bounds: tuple = None,
    target_elev: float = None,
) -> None:
    with rasterio.open(existing_path) as s1, rasterio.open(proposed_path) as s2, rasterio.open(diff_path) as s3:
        ex = s1.read(1)
        pr = s2.read(1)
        df = s3.read(1)
        bounds = s1.bounds

    unit_label = "m" if summary["units"] == "meters" else "ft"
    width_m = bounds.right - bounds.left
    height_m = bounds.top - bounds.bottom
    extent = [0, width_m, 0, height_m]

    elev_min = float(min(ex.min(), pr.min()))
    elev_max = float(max(ex.max(), pr.max()))
    vmax = max(float(np.max(np.abs(df))), 0.1)

    # =========================================================================
    # 1. STATIC 3-PANEL PNG 
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.2), dpi=200)
    fig.patch.set_facecolor("white")

    elev_str = f" | Balanced Pad Elevation: {target_elev:.2f} {unit_label}" if target_elev is not None else ""
    fig.suptitle(
        f"Automated LiDAR Earthwork & Site Grading Takeoff{elev_str}",
        fontsize=15,
        fontweight="bold",
        y=0.97,
    )

    im0 = axes[0].imshow(ex, cmap="terrain", vmin=elev_min, vmax=elev_max, extent=extent)
    axes[0].set_title("1. Existing Bare-Earth Terrain (LiDAR)", fontsize=11, fontweight="bold", pad=10)
    cb0 = plt.colorbar(im0, ax=axes[0], fraction=0.046, pad=0.04)
    cb0.set_label(f"Elevation ({unit_label})", fontsize=9, fontweight="bold")

    im1 = axes[1].imshow(pr, cmap="terrain", vmin=elev_min, vmax=elev_max, extent=extent)
    axes[1].set_title("2. Proposed Pad + 2:1 Side-Slope Tie-Ins", fontsize=11, fontweight="bold", pad=10)
    cb1 = plt.colorbar(im1, ax=axes[1], fraction=0.046, pad=0.04)
    cb1.set_label(f"Elevation ({unit_label})", fontsize=9, fontweight="bold")

    im2 = axes[2].imshow(df, cmap="RdBu", vmin=-vmax, vmax=vmax, extent=extent)
    axes[2].set_title("3. Earthwork Delta: Cut (Red) vs. Fill (Blue)", fontsize=11, fontweight="bold", pad=10)
    cb2 = plt.colorbar(im2, ax=axes[2], fraction=0.046, pad=0.04)
    cb2.set_label(f"Grade Change ({unit_label})  [+ Fill / - Cut]", fontsize=9, fontweight="bold")

    for idx, ax in enumerate(axes):
        ax.set_xlabel(f"Local Easting ({unit_label})", fontsize=9)
        if idx == 0:
            ax.set_ylabel(f"Local Northing ({unit_label})", fontsize=9)
        ax.tick_params(labelsize=8)

        if pad_bounds is not None:
            pxmin, pymin, pxmax, pymax = pad_bounds
            rect = patches.Rectangle(
                (pxmin - bounds.left, pymin - bounds.bottom),
                pxmax - pxmin,
                pymax - pymin,
                linewidth=1.5,
                edgecolor="black",
                linestyle="--",
                facecolor="none",
                label="Building Pad Footprint",
            )
            ax.add_patch(rect)
            if idx == 1:
                ax.legend(loc="upper right", fontsize=8, framealpha=0.9)

    footer_text = (
        f"TAKEOFF SUMMARY  |  Disturbed Area: {summary['disturbed_area_acres']} acres   •   "
        f"Excavation (Cut): {summary['cut_volume_cy']:,.0f} CY   •   "
        f"Embankment (Fill): {summary['fill_volume_cy']:,.0f} CY   •   "
        f"Net Balance: {summary['net_earthwork_cy']:+,.0f} CY ({summary['earthwork_status']})"
    )
    fig.text(
        0.5,
        0.02,
        footer_text,
        ha="center",
        fontsize=10.5,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#f0f4f8", edgecolor="#b0c4de"),
    )

    plt.tight_layout(rect=[0, 0.06, 1, 0.93])
    plt.savefig("outputs/earthwork_takeoff_preview.png", dpi=220)
    plt.close()

    # =========================================================================
    # 2. INTERACTIVE 3D HTML MODEL 
    # =========================================================================
    x_coords = np.linspace(0, width_m, ex.shape[1])
    y_coords = np.linspace(height_m, 0, ex.shape[0])

    cut_fill_scale = [
        [0.0, "#b2182b"],  
        [0.35, "#f4a582"],  
        [0.49, "#d9d2c5"],  
        [0.51, "#d9d2c5"],  
        [0.65, "#92c5de"],  
        [1.0, "#2166ac"],   
    ]

    custom_hover = np.dstack((ex, df))

    trace_proposed_cf = go.Surface(
        x=x_coords,
        y=y_coords,
        z=pr,
        surfacecolor=df,
        colorscale=cut_fill_scale,
        cmin=-vmax,
        cmax=vmax,
        customdata=custom_hover,
        hovertemplate=(
            f"<b>Easting:</b> %{{x:.1f}} {unit_label}<br>"
            f"<b>Northing:</b> %{{y:.1f}} {unit_label}<br>"
            f"<b>Proposed Elev:</b> %{{z:.2f}} {unit_label}<br>"
            f"<b>Existing Elev:</b> %{{customdata[0]:.2f}} {unit_label}<br>"
            f"<b>Cut / Fill:</b> %{{customdata[1]:+.2f}} {unit_label}<extra></extra>"
        ),
        colorbar=dict(
            title=dict(text=f"<b>Cut / Fill ({unit_label})</b><br>+ Fill / - Cut", side="right"),
            len=0.7,
            x=1.02,
        ),
        lighting=dict(ambient=0.65, diffuse=0.8, specular=0.1, roughness=0.8),
        contours=dict(
            z=dict(show=True, usecolormap=False, color="rgba(60,60,60,0.25)", width=1)
        ),
        name="Proposed Grade (Cut/Fill)",
        visible=True,
    )

    trace_existing_wire = go.Surface(
        x=x_coords,
        y=y_coords,
        z=ex,
        colorscale=[[0, "rgba(80,80,80,0.18)"], [1, "rgba(80,80,80,0.18)"]],
        showscale=False,
        opacity=0.35,
        hoverinfo="skip",
        contours=dict(
            x=dict(show=True, color="rgba(50,50,50,0.35)", width=1),
            y=dict(show=True, color="rgba(50,50,50,0.35)", width=1),
        ),
        name="Original Terrain Mesh",
        visible=True,
    )

    trace_existing_solid = go.Surface(
        x=x_coords,
        y=y_coords,
        z=ex,
        colorscale="Earth",
        colorbar=dict(title=dict(text=f"<b>Elevation ({unit_label})</b>", side="right"), len=0.7, x=1.02),
        hovertemplate=(
            f"<b>Easting:</b> %{{x:.1f}} {unit_label}<br>"
            f"<b>Northing:</b> %{{y:.1f}} {unit_label}<br>"
            f"<b>Existing Elev:</b> %{{z:.2f}} {unit_label}<extra></extra>"
        ),
        lighting=dict(ambient=0.65, diffuse=0.8, roughness=0.85),
        contours=dict(z=dict(show=True, color="rgba(40,40,40,0.3)", width=1)),
        name="Existing Terrain",
        visible=False,
    )

    traces = [trace_proposed_cf, trace_existing_wire, trace_existing_solid]

    if pad_bounds is not None and target_elev is not None:
        px0 = pad_bounds[0] - bounds.left
        px1 = pad_bounds[2] - bounds.left
        py0 = pad_bounds[1] - bounds.bottom
        py1 = pad_bounds[3] - bounds.bottom
        z_line = target_elev + 0.08

        traces.append(
            go.Scatter3d(
                x=[px0, px1, px1, px0, px0],
                y=[py0, py0, py1, py1, py0],
                z=[z_line] * 5,
                mode="lines",
                line=dict(color="black", width=5, dash="dash"),
                name="Building Pad Footprint",
                hoverinfo="skip",
                visible=True,
            )
        )

    fig3d = go.Figure(data=traces)

    has_pad = len(traces) == 4
    vis_cutfill_ghost = [True, True, False] + ([True] if has_pad else [])
    vis_cutfill_clean = [True, False, False] + ([True] if has_pad else [])
    vis_existing_only = [False, False, True] + ([False] if has_pad else [])

    fig3d.update_layout(
        title=dict(
            text=(
                f"<b>3D Site Grading & Earthwork Takeoff</b><br>"
                f"<span style='font-size:13px;color:#444;'>"
                f"Cut: <b>{summary['cut_volume_cy']:,.0f} CY</b> (Red)  |  "
                f"Fill: <b>{summary['fill_volume_cy']:,.0f} CY</b> (Blue)  |  "
                f"Net: <b>{summary['net_earthwork_cy']:+,.0f} CY</b> ({summary['earthwork_status']})"
                f"</span>"
            ),
            x=0.02,
            y=0.96,
        ),
        updatemenus=[
            dict(
                type="buttons",
                direction="right",
                x=0.02,
                y=0.88,
                xanchor="left",
                bgcolor="#f4f6f9",
                bordercolor="#cbd5e1",
                buttons=[
                    dict(label="Cut/Fill + Original Mesh", method="update", args=[{"visible": vis_cutfill_ghost}]),
                    dict(label="Proposed Grade Only", method="update", args=[{"visible": vis_cutfill_clean}]),
                    dict(label="Before: Existing LiDAR", method="update", args=[{"visible": vis_existing_only}]),
                ],
            )
        ],
        scene=dict(
            xaxis=dict(title=f"Local Easting ({unit_label})", backgroundcolor="#f8fafc", gridcolor="#e2e8f0"),
            yaxis=dict(title=f"Local Northing ({unit_label})", backgroundcolor="#f8fafc", gridcolor="#e2e8f0"),
            zaxis=dict(title=f"Elevation ({unit_label})", backgroundcolor="#f1f5f9", gridcolor="#cbd5e1"),
            aspectmode="manual",
            aspectratio=dict(x=1.0, y=1.0, z=0.35),
            camera=dict(eye=dict(x=1.45, y=-1.45, z=0.95)),
        ),
        margin=dict(l=0, r=20, b=0, t=80),
        paper_bgcolor="white",
    )

    fig3d.write_html("outputs/site_3d_preview.html", include_plotlyjs="cdn")
    print("[OK] Exported annotated outputs/earthwork_takeoff_preview.png and CDN-backed outputs/site_3d_preview.html")