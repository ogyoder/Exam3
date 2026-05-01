#region imports
from scipy.integrate import odeint
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import numpy as np
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
# these imports are necessary for drawing a matplotlib graph on my GUI
# no simple widget for this exists in QT Designer, so I have to add the widget in code.
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion


#region class definitions
#region specialized graphic items
class MassBlock(qtw.QGraphicsItem):
    """
    Graphics item representing a rectangular mass block (e.g., car body).

    Parameters
    ----------
    CenterX : float
        X-coordinate of the block center in scene coordinates.
    CenterY : float
        Y-coordinate of the block center in scene coordinates.
    width : float, optional
        Width of the block (default 30).
    height : float, optional
        Height of the block (default 10).
    parent : QGraphicsItem, optional
        Parent graphics item.
    pen : QPen, optional
        Pen used to draw the outline.
    brush : QBrush, optional
        Brush used to fill the block.
    name : str, optional
        Name used in the tooltip.
    mass : float, optional
        Mass value displayed in the tooltip.
    """

    def __init__(self, CenterX, CenterY, width=30, height=10, parent=None,
                 pen=None, brush=None, name='CarBody', mass=10):
        super().__init__(parent)
        self.x = CenterX
        self.y = CenterY
        self.pen = pen
        self.brush = brush
        self.width = width
        self.height = height
        self.top = self.y - self.height / 2
        self.left = self.x - self.width / 2
        self.rect = qtc.QRectF(self.left, self.top, self.width, self.height)
        self.name = name
        self.mass = mass
        self.transformation = qtg.QTransform()
        stTT = self.name + "\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(
            self.x, self.y, self.mass
        )
        self.setToolTip(stTT)

    def boundingRect(self):
        """
        Return the bounding rectangle of the mass block in scene coordinates.
        """
        bounding_rect = self.transformation.mapRect(self.rect)
        return bounding_rect

    def paint(self, painter, option, widget=None):
        """
        Paint the mass block using the provided QPainter.
        """
        self.transformation.reset()
        if self.pen is not None:
            painter.setPen(self.pen)
        if self.brush is not None:
            painter.setBrush(self.brush)

        self.top = -self.height / 2
        self.left = -self.width / 2
        self.rect = qtc.QRectF(self.left, self.top, self.width, self.height)
        painter.drawRect(self.rect)

        self.transformation.translate(self.x, self.y)
        self.setTransform(self.transformation)
        self.transformation.reset()
        # Debug bounding box (optional)
        # brPen = qtg.QPen()
        # brPen.setWidth(0)
        # painter.setPen(brPen)
        # painter.setBrush(qtc.Qt.NoBrush)
        # painter.drawRect(self.boundingRect())


class Wheel(qtw.QGraphicsItem):
    """
    Graphics item representing a wheel plus its associated mass block.

    Parameters
    ----------
    CenterX : float
        X-coordinate of the wheel center in scene coordinates.
    CenterY : float
        Y-coordinate of the wheel center in scene coordinates.
    radius : float, optional
        Radius of the wheel (default 10).
    parent : QGraphicsItem, optional
        Parent graphics item.
    pen : QPen, optional
        Pen used to draw the wheel outline.
    wheelBrush : QBrush, optional
        Brush used to fill the wheel.
    massBrush : QBrush, optional
        Brush used to fill the wheel mass block.
    name : str, optional
        Name used in the tooltip.
    mass : float, optional
        Mass value displayed in the tooltip.
    """

    def __init__(self, CenterX, CenterY, radius=10, parent=None, pen=None,
                 wheelBrush=None, massBrush=None, name='Wheel', mass=10):
        super().__init__(parent)
        self.x = CenterX
        self.y = CenterY
        self.pen = pen
        self.brush = wheelBrush
        self.radius = radius
        self.rect = qtc.QRectF(self.x - self.radius, self.y - self.radius,
                               self.radius * 2, self.radius * 2)
        self.name = name
        self.mass = mass
        self.transformation = qtg.QTransform()
        stTT = self.name + "\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(
            self.x, self.y, self.mass
        )
        self.setToolTip(stTT)
        self.massBlock = MassBlock(
            CenterX, CenterY,
            width=2 * radius * 0.85,
            height=radius / 3,
            pen=pen,
            brush=massBrush,
            name="Wheel Mass",
            mass=mass
        )

    def boundingRect(self):
        """
        Return the bounding rectangle of the wheel in scene coordinates.
        """
        bounding_rect = self.transformation.mapRect(self.rect)
        return bounding_rect

    def addToScene(self, scene):
        """
        Add the wheel and its mass block to the given QGraphicsScene.

        Parameters
        ----------
        scene : QGraphicsScene
            Scene to which the wheel and mass block are added.
        """
        scene.addItem(self)
        scene.addItem(self.massBlock)

    def paint(self, painter, option, widget=None):
        """
        Paint the wheel using the provided QPainter.
        """
        self.transformation.reset()
        if self.pen is not None:
            painter.setPen(self.pen)
        if self.brush is not None:
            painter.setBrush(self.brush)

        self.rect = qtc.QRectF(-self.radius, -self.radius,
                               self.radius * 2, self.radius * 2)
        painter.drawEllipse(self.rect)

        self.transformation.translate(self.x, self.y)
        self.setTransform(self.transformation)
        self.transformation.reset()
        # Debug bounding box (optional)
        # brPen = qtg.QPen()
        # brPen.setWidth(0)
        # painter.setPen(brPen)
        # painter.setBrush(qtc.Qt.NoBrush)
        # painter.drawRect(self.boundingRect())
#endregion


#region MVC for quarter car model
class CarModel:
    """
    Quarter car model storing parameters, simulation time, and results.

    Attributes
    ----------
    results : ndarray or None
        ODE solution array with columns [x1, x1dot, x2, x2dot].
    tmax : float
        Maximum simulation time in seconds.
    t : ndarray
        Time vector for the simulation.
    tramp : float
        Time required to traverse the ramp.
    angrad : float
        Ramp angle in radians.
    ymag : float
        Ramp height in meters.
    yangdeg : float
        Ramp angle in degrees.
    m1, m2 : float
        Masses of car body and wheel (kg).
    c1 : float
        Damping coefficient of suspension (N*s/m).
    k1, k2 : float
        Spring constants of suspension and tire (N/m).
    v : float
        Car speed in kph.
    mink1, maxk1 : float
        Minimum and maximum allowable suspension spring constants.
    mink2, maxk2 : float
        Minimum and maximum allowable tire spring constants.
    accel : ndarray or None
        Vertical acceleration of the car body in units of g.
    accelMax : float
        Maximum acceleration encountered in the simulation (g).
    accelLim : float
        Acceleration limit used as a penalty in optimization (g).
    SSE : float
        Sum of squared errors for the current parameter set.
    """

    def __init__(self):
        """
        Initialize the quarter car model with default parameters.
        """
        # time and ramp parameters
        self.results = []
        self.tmax = 3.0  # limit of timespan for simulation in seconds
        self.t = np.linspace(0, self.tmax, 200)
        self.tramp = 1.0  # time to traverse the ramp in seconds
        self.angrad = 0.1
        self.ymag = 6.0 / (12 * 3.3)  # ramp height in meters. default is 0.1515 m
        self.yangdeg = 45.0  # ramp angle in degrees. default is 45
        self.results = None

        # default physical parameters (consistent with GUI defaults)
        self.m1 = 450.0   # mass of car body in kg
        self.m2 = 20.0    # mass of wheel in kg
        self.c1 = 4500.0  # damping coefficient in N*s/m
        self.k1 = 15000.0  # spring constant of suspension in N/m
        self.k2 = 90000.0  # spring constant of tire in N/m
        self.v = 120.0    # velocity of car in kph

        # compute default min/max spring constants based on static compression
        g = 9.81
        # suspension: static compression between 3" and 6"
        comp1_min = 0.0762   # 3 in in meters
        comp1_max = 0.1524   # 6 in in meters
        # tire: static compression between 1.5" and 0.75"
        comp2_max = 0.0381   # 1.5 in in meters (softer)
        comp2_min = 0.01905  # 0.75 in in meters (stiffer)

        self.mink1 = self.m1 * g / comp1_max
        self.maxk1 = self.m1 * g / comp1_min
        self.mink2 = self.m1 * g / comp2_max
        self.maxk2 = self.m1 * g / comp2_min

        self.accel = None
        self.accelMax = 0.0
        self.accelLim = 2.0  # reasonable acceleration limit in g
        self.SSE = 0.0


class CarView:
    """
    View class for the quarter car model.

    This class manages:
    - The GUI widgets for input and display
    - The QGraphicsScene schematic
    - The matplotlib canvas and plotting

    Parameters
    ----------
    args : tuple
        (input_widgets, display_widgets) where
        input_widgets = (le_m1, le_v, le_k1, le_c1, le_m2, le_k2,
                         le_ang, le_tmax, chk_IncludeAccel)
        display_widgets = (gv_Schematic, chk_LogX, chk_LogY, chk_LogAccel,
                           chk_ShowAccel, lbl_MaxMinInfo,
                           layout_horizontal_main)
    """

    def __init__(self, args):
        self.input_widgets, self.display_widgets = args

        # unpack widgets with same names as they have on the GUI
        (self.le_m1, self.le_v, self.le_k1, self.le_c1,
         self.le_m2, self.le_k2, self.le_ang,
         self.le_tmax, self.chk_IncludeAccel) = self.input_widgets

        (self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel,
         self.chk_ShowAccel, self.lbl_MaxMinInfo,
         self.layout_horizontal_main) = self.display_widgets

        # creating a canvas to draw a figure for the car model
        self.figure = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.layout_horizontal_main.addWidget(self.canvas)

        # axes for plotting
        self.ax = self.figure.add_subplot()
        if self.ax is not None:
            self.ax1 = self.ax.twinx()
        else:
            self.ax1 = None

        self.buildScene()

    def updateView(self, model=None):
        """
        Update the GUI widgets and plot based on the current model state.

        Parameters
        ----------
        model : CarModel
            The model instance containing the latest simulation results.
        """
        if model is None:
            return

        self.le_m1.setText("{:0.2f}".format(model.m1))
        self.le_k1.setText("{:0.2f}".format(model.k1))
        self.le_c1.setText("{:0.2f}".format(model.c1))
        self.le_m2.setText("{:0.2f}".format(model.m2))
        self.le_k2.setText("{:0.2f}".format(model.k2))
        self.le_ang.setText("{:0.2f}".format(model.yangdeg))
        self.le_tmax.setText("{:0.2f}".format(model.tmax))

        stTmp = "k1_min = {:0.2f}, k1_max = {:0.2f}\n" \
                "k2_min = {:0.2f}, k2_max = {:0.2f}\n".format(
                    model.mink1, model.maxk1, model.mink2, model.maxk2
                )
        stTmp += "SSE = {:0.2f}".format(model.SSE)
        self.lbl_MaxMinInfo.setText(stTmp)

        self.doPlot(model)

    def buildScene(self):
        """
        Build the QGraphicsScene schematic for the quarter car model.
        """
        # create a scene object
        self.scene = qtw.QGraphicsScene()
        self.scene.setObjectName("MyScene")
        self.scene.setSceneRect(-200, -200, 400, 400)  # xLeft, yTop, Width, Height

        # set the scene for the graphics view object
        self.gv_Schematic.setScene(self.scene)

        # make some pens and brushes for drawing
        self.setupPensAndBrushes()

        # wheel and car body
        self.Wheel = Wheel(
            0, 50, 50,
            pen=self.penWheel,
            wheelBrush=self.brushWheel,
            massBrush=self.brushMass,
            name="Wheel"
        )
        self.CarBody = MassBlock(
            0, -70, 100, 30,
            pen=self.penWheel,
            brush=self.brushMass,
            name="Car Body",
            mass=150
        )
        self.Wheel.addToScene(self.scene)
        self.scene.addItem(self.CarBody)

        # region: additional schematic elements (simple representation)
        # road line
        road_pen = qtg.QPen(qtg.QColor("black"))
        road_pen.setWidth(2)
        self.scene.addLine(-150, 100, 150, 100, road_pen)

        # ramp line (approximate)
        ramp_pen = qtg.QPen(qtg.QColor("blue"))
        ramp_pen.setWidth(2)
        self.scene.addLine(-50, 100, 50, 40, ramp_pen)

        # simple spring representation between body and wheel
        spring_pen = qtg.QPen(qtg.QColor("green"))
        spring_pen.setWidth(1)
        self.scene.addLine(0, -55, 0, 35, spring_pen)

        # simple damper representation (vertical line + box)
        damper_pen = qtg.QPen(qtg.QColor("red"))
        damper_pen.setWidth(1)
        self.scene.addLine(20, -55, 20, 35, damper_pen)
        self.scene.addRect(15, -20, 10, 20, damper_pen)
        # endregion

    def setupPensAndBrushes(self):
        """
        Setup pens and brushes used for drawing the schematic.
        """
        self.penWheel = qtg.QPen(qtg.QColor("orange"))
        self.penWheel.setWidth(1)
        self.brushWheel = qtg.QBrush(qtg.QColor.fromHsv(35, 255, 255, 64))
        self.brushMass = qtg.QBrush(qtg.QColor(200, 200, 200, 128))

    def doPlot(self, model=None):
        """
        Plot the car body and wheel positions (and optionally acceleration).

        Parameters
        ----------
        model : CarModel
            The model instance containing the latest simulation results.
        """
        if model is None or model.results is None:
            return

        ax = self.ax
        ax1 = self.ax1

        # plot result of odeint solver
        QTPlotting = True  # assumes we are plotting onto a QT GUI form
        if ax is None:
            ax = plt.subplot()
            ax1 = ax.twinx()
            QTPlotting = False  # actually, we are just using CLI and showing the plot

        ax.clear()
        ax1.clear()

        t = model.t
        ycar = model.results[:, 0]
        ywheel = model.results[:, 2]
        accel = model.accel

        # x-axis scaling
        if self.chk_LogX.isChecked():
            ax.set_xlim(0.001, model.tmax)
            ax.set_xscale('log')
        else:
            ax.set_xlim(0.0, model.tmax)
            ax.set_xscale('linear')

        # y-axis scaling for position
        if self.chk_LogY.isChecked():
            ax.set_ylim(0.0001, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('log')
        else:
            ax.set_ylim(0.0, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('linear')

        ax.plot(t, ycar, 'b-', label='Body Position')
        ax.plot(t, ywheel, 'r-', label='Wheel Position')

        # acceleration plot
        if self.chk_ShowAccel.isChecked() and accel is not None:
            ax1.plot(t, accel, 'g-', label='Body Accel')
            ax1.axhline(y=accel.max(), color='orange')  # horizontal line at accel.max()
            ax1.set_yscale('log' if self.chk_LogAccel.isChecked() else 'linear')

        # add axis labels
        ax.set_ylabel("Vertical Position (m)",
                      fontsize='large' if QTPlotting else 'medium')
        ax.set_xlabel("time (s)",
                      fontsize='large' if QTPlotting else 'medium')
        ax1.set_ylabel("Y'' (g)",
                       fontsize='large' if QTPlotting else 'medium')

        ax.legend()
        ax.axvline(x=model.tramp)  # vertical line at tramp
        ax.axhline(y=model.ymag)   # horizontal line at ymag

        # modify the tick marks
        ax.tick_params(axis='both', which='both', direction='in', top=True,
                       labelsize='large' if QTPlotting else 'medium')
        ax1.tick_params(axis='both', which='both', direction='in', right=True,
                        labelsize='large' if QTPlotting else 'medium')

        # show the plot
        if not QTPlotting:
            plt.show()
        else:
            self.canvas.draw()
#endregion


class CarController:
    """
    Controller for the quarter car model.

    Responsibilities
    ----------------
    - Read parameters from GUI widgets
    - Solve the ODE system for the quarter car model
    - Compute acceleration
    - Compute SSE for optimization
    - Call scipy.optimize.minimize to optimize k1, c1, k2
    - Update the view with new results

    Parameters
    ----------
    args : tuple
        (input_widgets, display_widgets) as described in CarView.
    """

    def __init__(self, args):
        """
        Initialize the controller with GUI widgets and create model and view.
        """
        self.input_widgets, self.display_widgets = args

        # unpack widgets with same names as they have on the GUI
        (self.le_m1, self.le_v, self.le_k1, self.le_c1,
         self.le_m2, self.le_k2, self.le_ang,
         self.le_tmax, self.chk_IncludeAccel) = self.input_widgets

        (self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel,
         self.chk_ShowAccel, self.lbl_MaxMinInfo,
         self.layout_horizontal_main) = self.display_widgets

        self.model = CarModel()
        self.view = CarView(args)

    def ode_system(self, X, t):
        """
        ODE system for the quarter car model.

        State vector
        -----------
        X = [x1, x1dot, x2, x2dot]

        where
        x1 : float
            Car body vertical position (m).
        x1dot : float
            Car body vertical velocity (m/s).
        x2 : float
            Wheel vertical position (m).
        x2dot : float
            Wheel vertical velocity (m/s).

        Parameters
        ----------
        X : list or ndarray
            Current state vector [x1, x1dot, x2, x2dot].
        t : float
            Current time (s).

        Returns
        -------
        list
            Derivatives [x1dot, x1ddot, x2dot, x2ddot].
        """
        # define the forcing function equation for the linear ramp
        # It takes self.model.tramp time to climb the ramp, so y position is
        # a linear function of time.
        if t < self.model.tramp:
            y = self.model.ymag * (t / self.model.tramp)
        else:
            y = self.model.ymag

        x1 = X[0]      # car position in vertical direction
        x1dot = X[1]   # car velocity in vertical direction
        x2 = X[2]      # wheel position in vertical direction
        x2dot = X[3]   # wheel velocity in vertical direction

        # write the non-trivial equations in vertical direction
        # m1 * x1ddot = -c1(x1dot - x2dot) - k1(x1 - x2)
        x1ddot = (-self.model.c1 * (x1dot - x2dot)
                  - self.model.k1 * (x1 - x2)) / self.model.m1

        # m2 * x2ddot =  c1(x1dot - x2dot) + k1(x1 - x2) - k2(x2 - y)
        x2ddot = (self.model.c1 * (x1dot - x2dot)
                  + self.model.k1 * (x1 - x2)
                  - self.model.k2 * (x2 - y)) / self.model.m2

        # return the derivatives of the input state vector
        return [x1dot, x1ddot, x2dot, x2ddot]

    def calculate(self, doCalc=True):
        """
        Read parameters from GUI, update model, and optionally run simulation.

        Parameters
        ----------
        doCalc : bool, optional
            If True, run the ODE solver and update SSE/plot.
        """
        # Step 1. Read from the widgets
        self.model.m1 = float(self.le_m1.text())
        self.model.m2 = float(self.le_m2.text())
        self.model.c1 = float(self.le_c1.text())
        self.model.k1 = float(self.le_k1.text())
        self.model.k2 = float(self.le_k2.text())
        self.model.v = float(self.le_v.text())

        # recalculate min and max k values based on static compression ranges
        g = 9.81
        # suspension: 3" to 6"
        comp1_min = 0.0762   # 3 in
        comp1_max = 0.1524   # 6 in
        # tire: 1.5" to 0.75"
        comp2_max = 0.0381   # 1.5 in
        comp2_min = 0.01905  # 0.75 in

        self.model.mink1 = self.model.m1 * g / comp1_max
        self.model.maxk1 = self.model.m1 * g / comp1_min
        self.model.mink2 = self.model.m1 * g / comp2_max
        self.model.maxk2 = self.model.m1 * g / comp2_min

        ymag = 6.0 / (12.0 * 3.3)  # This is the height of the ramp in m
        if ymag is not None:
            self.model.ymag = ymag

        self.model.yangdeg = float(self.le_ang.text())
        self.model.tmax = float(self.le_tmax.text())

        if doCalc:
            self.doCalc()
            # compute SSE for current parameters without optimization penalties
            self.SSE((self.model.k1, self.model.c1, self.model.k2),
                     optimizing=False)
            self.view.updateView(self.model)

    def setWidgets(self, w):
        """
        (Legacy hook) Set widgets from an external source if needed.

        Parameters
        ----------
        w : tuple
            Tuple of widgets; not used in this implementation.
        """
        self.view.setWidgets(w)
        self.chk_IncludeAccel = self.view.chk_IncludeAccel

    def doCalc(self, doPlot=True, doAccel=True):
        """
        Solve the differential equations for the quarter car model.

        Parameters
        ----------
        doPlot : bool, optional
            If True, update the plot after solving.
        doAccel : bool, optional
            If True, compute acceleration from the velocity results.
        """
        # convert speed to m/s from kph
        v = 1000.0 * self.model.v / 3600.0

        # convert angle to radians
        self.model.angrad = self.model.yangdeg * math.pi / 180.0

        # calculate time to traverse ramp
        self.model.tramp = self.model.ymag / (math.sin(self.model.angrad) * v)

        # time vector
        self.model.t = np.linspace(0, self.model.tmax, 2000)

        # initial conditions
        ic = [0, 0, 0, 0]

        # run odeint solver
        self.model.results = odeint(self.ode_system, ic, self.model.t)

        if doAccel:
            self.calcAccel()
        if doPlot:
            self.doPlot()

    def calcAccel(self):
        """
        Calculate the acceleration in the vertical direction using
        a forward/backward difference formula.

        Returns
        -------
        bool
            True when acceleration has been successfully computed.
        """
        N = len(self.model.t)
        self.model.accel = np.zeros(shape=N)
        vel = self.model.results[:, 1]

        for i in range(N):
            if i == N - 1:
                # backward difference at the last point
                h = self.model.t[i] - self.model.t[i - 1]
                self.model.accel[i] = (vel[i] - vel[i - 1]) / (9.81 * h)
            else:
                # forward difference
                h = self.model.t[i + 1] - self.model.t[i]
                self.model.accel[i] = (vel[i + 1] - vel[i]) / (9.81 * h)

        self.model.accelMax = self.model.accel.max()
        return True

    def OptimizeSuspension(self):
        """
        Optimize the suspension parameters (k1, c1, k2) using Nelder-Mead.

        Steps
        -----
        1. Set parameters based on GUI inputs (without running full calc).
        2. Make an initial guess for k1, c1, k2.
        3. Use scipy.optimize.minimize to minimize SSE.
        4. Update the model and view with optimized values.
        """
        # Step 1: set parameters based on GUI inputs
        self.calculate(doCalc=False)

        # Step 2: initial guess for k1, c1, k2
        x0 = np.array([self.model.k1, self.model.c1, self.model.k2],
                      dtype=float)

        # Step 3: optimize using Nelder-Mead
        answer = minimize(self.SSE, x0, method='Nelder-Mead')

        # update model with optimized values
        self.model.k1, self.model.c1, self.model.k2 = answer.x

        # recompute with optimized parameters and update view
        self.doCalc()
        self.SSE((self.model.k1, self.model.c1, self.model.k2),
                 optimizing=False)
        self.view.updateView(self.model)

    def SSE(self, vals, optimizing=True):
        """
        Calculate the sum of squared errors between the contour of the road
        and the car body position, with optional penalty terms.

        Parameters
        ----------
        vals : iterable
            New values for (k1, c1, k2).
        optimizing : bool, optional
            If True, apply penalty terms for constraint violations.

        Returns
        -------
        float
            Sum of squared errors (with penalties if optimizing=True).
        """
        k1, c1, k2 = vals  # unpack the new values for k1, c1, k2
        self.model.k1 = k1
        self.model.c1 = c1
        self.model.k2 = k2

        # solve the ODE system with the new values of k1, c1, k2
        self.doCalc(doPlot=False)

        SSE = 0.0
        for i in range(len(self.model.results[:, 0])):
            t = self.model.t[i]
            y = self.model.results[:, 0][i]

            if t < self.model.tramp:
                ytarget = self.model.ymag * (t / self.model.tramp)
            else:
                ytarget = self.model.ymag

            SSE += (y - ytarget) ** 2

        # penalty functions if the constants are too small or out of range
        if optimizing:
            if k1 < self.model.mink1 or k1 > self.model.maxk1:
                SSE += 100.0
            if c1 < 10.0:
                SSE += 100.0
            if k2 < self.model.mink2 or k2 > self.model.maxk2:
                SSE += 100.0

            # acceleration penalty if above limit and user wants it included
            if (self.model.accelMax > self.model.accelLim and
                    self.chk_IncludeAccel.isChecked()):
                SSE += (self.model.accelMax - self.model.accelLim) ** 2

        self.model.SSE = SSE
        return SSE

    def doPlot(self):
        """
        Convenience wrapper to call the view's plotting function.
        """
        self.view.doPlot(self.model)
#endregion
#endregion


def main():
    """
    Simple CLI entry point for testing (not used by the GUI app).

    This function creates a controller with dummy widgets and runs
    a default calculation. The main GUI entry point is in Car_app.py.
    """
    # This main is only a placeholder; the real app is launched via Car_app.py.
    # You can ignore this for normal GUI use.
    pass


if __name__ == '__main__':
    main()
