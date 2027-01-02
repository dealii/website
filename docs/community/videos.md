# Videos

Videos of simulations with deal.II, newest first. The home page shows them on a
timeline. The links go to YouTube.

<!--
To add a video, copy an entry and change it. The timeline on the front page is
generated from this page and needs the line with the date, the author, and the link
exactly in this form. Save the preview image as docs/assets/videos/<id>.jpg, where
<id> is the last part of the link.
-->

## ASPECT-Landlab volcano growth

August 13, 2026 | Daniel Douglas | [Video](https://www.youtube-nocookie.com/embed/89I6K-BkTNo)

An ASPECT geodynamic model coupled to a LandLab surface evolution model. The
ASPECT model prescribes two sources of melt which rotate in a circle, forming
plumes (red contours) which rise upwards due to buoyancy forces. The melt
reaches a depth of extraction (transparent white plane), where it is removed
from the ASPECT model.

The volume of melt extracted from ASPECT is computed and is sent to the Landlab
model where it is routed across the surface using a Bingham visco-plastic
rheology, building a volcano. The yellow surface imposed on the Landlab
topography shows where lava is being vented onto the surface.

## Fluidization of 32M particles in a fluidized bed

February 10, 2026 | Bruno Blais | [Video](https://www.youtube-nocookie.com/embed/ymBhDx1im0E)

Fluidization of 32 million particles ( d = 210 μm ) in a 7.5 × 7.5 × 22.5 cm
channel, resolved with 24 million CFD cells using Lethe. This case follows the
benchmark configuration from Pepiot & Desjardins (2012) and highlights what
high-fidelity CFD–DEM can deliver at scale: particle clustering, bubble-like
void structures, and evolving solids holdup patterns. Simulation took two days
with approx. 1000 cores.

## Fluidization of Geldart B particles in a fluidized bed

December 20, 2025 | Bruno Blais | [Video](https://www.youtube-nocookie.com/embed/UCfOCxkLmhk)

Simulation of the fluidization of Geldart B particles with CFD-DEM. Main
characteristics: Particles are 400 microns in diameter and have a density of 500
kg/m^3; The inlet velocity is 0.5 m/s which is approx. 2.5 U_mf; There are 3M
particles and approx. 1M CFD cells. Simulations carried out using the Lethe
open-source CFD-DEM software: <https://chaos-polymtl.github.io/lethe>

## Damage evolution and crack formation in a layered medium

August 14, 2025 | Wasim Niyaz Munshi and Wolfgang Bangerth | [Video](https://www.youtube-nocookie.com/embed/PY23vWd1hvE)

This video shows the evolution of damage and the ultimate formation of cracks
that break the entire specimen in a plate with a hole in the middle that is
stretched from the right. The plate is a laminate that consists of four layers
that are each anisotropic and whose principal directions differ from layer to
layer. Note: This simulation is not validated, i.e., we do not know whether the
solution shown here corresponds to actual experiments. Simulation by Wasim Niyaz
Munshi (Indian Institute of Technology Madras); visualization by Wolfgang
Bangerth (Colorado State University).

## Continental extension with intrusions without dilation

April 25, 2025 | Menno Fraters | [Video](https://www.youtube-nocookie.com/embed/3lcSkhgCxL0)

This movie shows a continental extension model where intrusion locations (white
lines) are computed based on where and how much melt (red line) is generated.
Each timestep is 20.000 years. The intrusions last one timestep and start at
around 15Myr.

## Layering of subduction models with thermodynamic effects

November 27, 2024 | Ranpeng Li | [Video](https://www.youtube-nocookie.com/embed/hZB_ZIl748U)

When incorporating thermodynamic effects, simple subduction models can turn very
complicated.

## Pressure and Reynolds number evolution through porous monolith

July 17, 2024 | Bruno Blais | [Video](https://www.youtube-nocookie.com/embed/iEEoNPza3gw)

Steady state incompressible flow in porous monolith using pore-resolved CFD and
sharp interface immersed boundary method.

Simulations carried out using the Lethe open-source CFD software:
<https://chaos-polymtl.github.io/lethe>

## High-fidelity shallow water dam break simulation

June 11, 2024 | Matthias Maier | [Video](https://www.youtube-nocookie.com/embed/OYWOCclJSgc)

High-fidelity dam break simulation with realistic topography data from the
United States Geological Survey 3D Elevation Program. The computation was
performed with 58,735,617 degrees of freedom per component on 768 MPI ranks.
More details in the preprint: <https://arxiv.org/abs/2403.17123> The numerical
solver is available as open source software
<https://github.com/conservation-laws/ryujin>.

The vertical direction is scaled by a factor of 10. The timescale is 2h.

Disclaimer: This topography and flow configuration was chosen purely for
demonstration purposes for our numerical scheme. It is not particularly
realistic: we do not factor in the finite amount of water stored in the upper
basin (as it is in fact not fully simulated); we make no attempt of creating a
realistic initial configuration of the downstream river with correct water
height and stream velocity; and the Geological Survey does not contain
bathymetry information of the river bed.

## Turbulent Taylor Couette flow

March 30, 2024 | Lethe | [Video](https://www.youtube-nocookie.com/embed/bRa04yMDsXo)

Simulation of the start of a Taylor-Couette instability at a Reynolds number of 4000.
Simulated with the open-source software Lethe:
<https://chaos-polymtl.github.io/lethe>

## Mantle convection driven by 1 billion years of plate motion history (p-T-dependent conductivity)

March 8, 2024 | Juliane Dannberg | [Video](https://www.youtube-nocookie.com/embed/G7gK6ME04dA)

Visualization of a numerical global mantle convection model, computed with the
ASPECT code. From the study "Changes in core-mantle boundary heat flux patterns
throughout the supercontinent cycle" (2024, GJI,
<https://doi.org/10.1093/gji/ggae075>) by Juliane Dannberg, René Gassmöller,
Daniele Thallner, Frederick LaCombe, and Courtney Sprain. Specifically, this
video shows the evolution of a model with an intrinsically dense layer at the
base of the mantle and a pressure- and temperature-dependent thermal
conductivity. White-to-blue colors represent subducted slabs (material that is
at least 200 K colder than the mantle adiabat) below 670 km depth, with deeper
hues of blue indicating greater pressure/depth. Yellow-to-orange colors
highlight the distribution of intrinsically dense basaltic material at the base
of the mantle, with lighter yellow indicating greater pressure/depth. The red
stripes at the Earth’s surface show regions of high deformation rate,
illustrating the location of plate boundaries. The left panel displays the
African hemisphere, the right panel the Pacific hemisphere.

## Compressible Euler equations

July 29, 2023 | Matthias Maier | [Video](https://www.youtube-nocookie.com/embed/ig7R3yA7CtE)

Compressible Euler equation with Jones-Wilkins-Lee equation of state. Joint work
with Eric Tovar (LANL). Invariant-domain preserving compressible Euler solver
based on the finite element toolkit deal.II. The simulation was done with 88
million degrees of freedom (continuous Q1 finite elements) per component.

## Transonic 2D flow around Onera OAT15a airfoil at Mach 0.73

May 5, 2021 | Matthias Maier | [Video](https://www.youtube-nocookie.com/embed/yM2rT3teakE)

Transonic flow around the supercritical Onera OAT15a airfoil at Mach 0.73 and 7
degrees angle of attack. The free stream state is that of air at sea level, the
airfoil has a chord length of 23cm. The chord Reynolds number is about 3
million. Invariant-domain preserving compressible Navier-Stokes solver based on
the finite element toolkit deal.II. References:
<https://arxiv.org/abs/2007.00094> <https://arxiv.org/abs/2009.06022>

## Subduction of earth's plates with development of crystal orientations

April 26, 2021 | Menno Fraters | [Video](https://www.youtube-nocookie.com/embed/Jmh3PCpO_M8)

This movie shows the development of CPO in a simple 3D subduction zone. The
numbers on the figures are in meters. The figures on the left are the top view,
while the right figures are a cross section. In each sub figure, the top image
shows the velocity field with the arrows, where the size of the arrows are
determined by the velocity magnitude and the color the depth, and on the right
side the cross section colors show the viscosity field. In the top left figure,
the top 150km has been removed to better show the velocity field below. The
bottom figure of each sub figure shows the direction of the largest elastic
eigenvector, colored by the active olivine fabric type and scaled by the
integrated strain invariant such that the size of the cylinder does not grow
beyond a integrated strain invariant of 0.5, and on the right side the cross
section colors show the background shows the water content. The background on
the right pictures is located at 550km, and the arrows and cylinders are cut off
up to 450km. This movie is part of Fraters and Billen (submitted). Preprint
available at <https://doi.org/10.1002/essoar.10506908.1>.

## 3D Turek FSI at Re=2000

April 19, 2021 | Michał Wichrowski | [Video](https://www.youtube-nocookie.com/embed/7TaC1dTfAQY)

The Video is 5 times slower than real-time.

Channel cross section: 0.41x0.41  
Average inlet velocity 5, parabolic velocity profile.  
"Flag" width: 0.3  
Fluid: viscosity = 0.25, density =1000  
Solid: incompressible Mooney-Rivlin, shear modulus = 0.1e6, density = 1e3

## Supersonic (Mach 3) flow around cylinder

May 26, 2020 | Matthias Maier | [Video](https://www.youtube-nocookie.com/embed/xIwJZlsXpZ4)

Invariant-domain preserving compressible Euler solver based on the finite
element toolkit deal.II. The simulation was done with 38 million degrees of
freedom (continuous Q1 finite elements) per component.

## Supersonic (Mach 3) 3D flow around cylinder

April 10, 2020 | Matthias Maier | [Video](https://www.youtube-nocookie.com/embed/vBCRAF_c8m8)

Invariant-domain preserving compressible Euler solver based on the finite
element toolkit deal.II. Collaborative work with Martin Kronbichler (Bochum
University, Germany) and Ignacio Tomas (Texas Tech University). The video shows
a 3D simulation of a compressible Euler flow past a cylinder at Mach 3.

The simulation was done with 1,817 million degrees of freedom (continuous Q1
finite elements) per component (for a total of 9.09 billion spatial degrees of
freedom) and ran on 30720 MPI ranks. The code achieved an average throughput of
969M gridpoints per second (0.04M gridpoints per second per CPU). The outer two
cutplanes show a "Schlieren plot": the magnitude of the gradient of the density
is shown on an exponential scale from white (low) to black (high). All other
cutplanes show the magnitude of the vorticity on a white (low) - yellow (medium) -
red (high) scale. (The scales of the individual cutplanes have been adjusted for
a nicer visualization.)

## deal.II-version-history

October 20, 2016 | Wolfgang Bangerth | [Video](https://www.youtube-nocookie.com/embed/xEQoBLVDhY4?start=5)

A visualization of the deal.II development history from 1997 to 2016.

The video neatly shows how the sub-directories for the testsuite have rapidly
grown to contain many more files than the library itself, as well as the
relatively static (and deeply nested) directories for bundled libraries such as
boost and umfpack. It also shows how many more people contribute to the
development of this library today than in the early days!

The video was generated with the command
`gource --hide filenames,dirnames -s 0.001 -o revisions -r 60 --output-ppm-stream - | avconv -y -r 60 -f image2pipe -vcodec ppm -i - -b 65536K movie.mp4`

## Convection in a box

October 15, 2013 | Wolfgang Bangerth | [Video](https://www.youtube-nocookie.com/embed/_bKqU_P4j48)

Convection in a box with heated bottom and cooled top. Solved with the finite
element code ASPECT (<http://aspect.dealii.org>) using the 3dbox.prm input file
set up by Timo Heister. Simulation by Wolfgang Bangerth on 64 cores. The
simulation has ~10M unknowns and runs for ~10,000 time steps. Further discussion
can be found in the Aspect manual.

This research has been funded through the National Science Foundation under
Award No. EAR-0949446 and The University of California -- Davis, and through the
National Science Foundation under Award No. OCI-1148116.
