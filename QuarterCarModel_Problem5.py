#region imports
from scipy.integrate import odeint
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import numpy as np
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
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
#endregion


#region MVC for quarter car model
class CarModel:
    """
    Quarter car model storing parameters, simulation time, and results.
    """

    def __init__(self):
        """
        Initialize the quarter car model with default parameters.
        """
        # time and ramp parameters
        self.results = None
        self.tmax = 3.0
        self.t = np.linspace(0, self.tmax, 200)
        self.tramp = 1.0
        self.angrad = 0.1
        self.ymag = 6.0 / (12 * 3.3)
        self.yangdeg = 45.0

        # default physical parameters (consistent with GUI defaults)
        self.m1 = 450.0
        self.m2 = 20.0
        self.c1 = 4500.0
        self.k1 = 15000.0
        self.k2 = 90000.0
        self.v = 120.0

        # min/max spring constants from static compression ranges
        g = 9.81
        comp1_min = 0.0762   # 3 in
        comp1_max = 0.1524   # 6 in
        comp2_max = 0.0381   # 1.5 in
        comp2_min = 0.01905  # 0.75 in

        self.mink1 = self.m1 * g / comp1_max
        self.maxk1 = self.m1 * g / comp1_min
        self.mink2 = self.m1 * g / comp2_max
        self.maxk2 = self.m1 * g / comp2_min

        # acceleration and forces
        self.accel = None
        self.accelMax = 0.0
        self.accelLim = 2.0  # g
        self.F_k1 = None
        self.F_k2 = None
        self.F_c1 = None

        self.SSE = 0.0


class CarView:
    """
    View class for the quarter car model.

    Manages:
    - GUI widgets for input and display
    - QGraphicsScene schematic
    - Two matplotlib canvases in a tab widget:
      * Position vs. time
      * Force vs. time
    """

    def __init__(self, args):
        """
        Initialize the view with input and display widgets.

        Parameters
        ----------
        args : tuple
            (input_widgets, display_widgets)
        """
        self.input_widgets, self.display_widgets = args

        (self.le_m1, self.le_v, self.le_k1, self.le_c1,
         self.le_m2, self.le_k2, self.le_ang,
         self.le_tmax, self.chk_IncludeAccel) = self.input_widgets

        (self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel,
         self.chk_ShowAccel, self.lbl_MaxMinInfo,
         self.layout_horizontal_main) = self.display_widgets

        # region tabbed plotting setup
        self.tabs = qtw.QTabWidget()
        self.layout_horizontal_main.addWidget(self.tabs)

        # --- Tab 1: Position vs Time ---
        self.fig_pos = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas_pos = FigureCanvasQTAgg(self.fig_pos)
        self.ax_pos = self.fig_pos.add_subplot()
        self.ax_pos2 = self.ax_pos.twinx()

        tab1 = qtw.QWidget()
        tab1_layout = qtw.QVBoxLayout()
        tab1_layout.addWidget(self.canvas_pos)
        tab1.setLayout(tab1_layout)
        self.tabs.addTab(tab1, "Position vs. Time")

        # --- Tab 2: Force vs Time ---
        self.fig_force = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas_force = FigureCanvasQTAgg(self.fig_force)
        self.ax_force = self.fig_force.add_subplot()

        tab2 = qtw.QWidget()
        tab2_layout = qtw.QVBoxLayout()
        tab2_layout.addWidget(self.canvas_force)
        tab2.setLayout(tab2_layout)
        self.tabs.addTab(tab2, "Force vs. Time")
        # endregion

        self.buildScene()

    def updateView(self, model=None):
        """
        Update the GUI widgets and plots based on the current model state.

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
        self.plotForces(model)

    def buildScene(self):
        """
        Build the QGraphicsScene schematic for the quarter car model.
        """
        self.scene = qtw.QGraphicsScene()
        self.scene.setObjectName("MyScene")
        self.scene.setSceneRect(-200, -200, 400, 400)
        self.gv_Schematic.setScene(self.scene)

        self.setupPensAndBrushes()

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

        # simple road and ramp
        road_pen = qtg.QPen(qtg.QColor("black"))
        road_pen.setWidth(2)
        self.scene.addLine(-150, 100, 150, 100, road_pen)

        ramp_pen = qtg.QPen(qtg.QColor("blue"))
        ramp_pen.setWidth(2)
        self.scene.addLine(-50, 100, 50, 40, ramp_pen)

        # simple spring and damper
        spring_pen = qtg.QPen(qtg.QColor("green"))
        spring_pen.setWidth(1)
        self.scene.addLine(0, -55, 0, 35, spring_pen)

        damper_pen = qtg.QPen(qtg.QColor("red"))
        damper_pen.setWidth(1)
        self.scene.addLine(20, -55, 20, 35, damper_pen)
        self.scene.addRect(15, -20, 10, 20, damper_pen)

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
        Plot the car body and wheel positions (and optionally acceleration)
        on the Position vs. Time tab.

        Parameters
        ----------
        model : CarModel
            The model instance containing the latest simulation results.
        """
        if model is None or model.results is None:
            return

        ax = self.ax_pos
        ax1 = self.ax_pos2

        QTPlotting = True
        if ax is None:
            ax = plt.subplot()
            ax1 = ax.twinx()
            QTPlotting = False

        ax.clear()
        ax1.clear()

        t = model.t
        ycar = model.results[:, 0]
        ywheel = model.results[:, 2]
        accel = model.accel

        if self.chk_LogX.isChecked():
            ax.set_xlim(0.001, model.tmax)
            ax.set_xscale('log')
        else:
            ax.set_xlim(0.0, model.tmax)
            ax.set_xscale('linear')

        if self.chk_LogY.isChecked():
            ax.set_ylim(0.0001, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('log')
        else:
            ax.set_ylim(0.0, max(ycar.max(), ywheel.max() * 1.05))
            ax.set_yscale('linear')

        ax.plot(t, ycar, 'b-', label='Body Position')
        ax.plot(t, ywheel, 'r-', label='Wheel Position')

        if self.chk_ShowAccel.isChecked() and accel is not None:
            ax1.plot(t, accel, 'g-', label='Body Accel')
            ax1.axhline(y=accel.max(), color='orange')
            ax1.set_yscale('log' if self.chk_LogAccel.isChecked() else 'linear')

        ax.set_ylabel("Vertical Position (m)",
                      fontsize='large' if QTPlotting else 'medium')
        ax.set_xlabel("time (s)",
                      fontsize='large' if QTPlotting else 'medium')
        ax1.set_ylabel("Y'' (g)",
                       fontsize='large' if QTPlotting else 'medium')

        ax.legend()
        ax.axvline(x=model.tramp)
        ax.axhline(y=model.ymag)

        ax.tick_params(axis='both', which='both', direction='in', top=True,
                       labelsize='large' if QTPlotting else 'medium')
        ax1.tick_params(axis='both', which='both', direction='in', right=True,
                        labelsize='large' if QTPlotting else 'medium')

        if not QTPlotting:
            plt.show()
        else:
            self.canvas_pos.draw()

    def plotForces(self, model):
        """
        Plot spring and damper forces vs. time on the Force vs. Time tab.

        Parameters
        ----------
        model : CarModel
            The model instance containing the latest simulation results.
        """
        if model.results is None or model.F_k1 is None:
            return

        self.ax_force.clear()

        t = model.t
        self.ax_force.plot(t, model.F_k1, label="Suspension Spring (k1)")
        self.ax_force.plot(t, model.F_k2, label="Tire Spring (k2)")
        self.ax_force.plot(t, model.F_c1, label="Damper (c1)")

        self.ax_force.set_xlabel("Time (s)")
        self.ax_force.set_ylabel("Force (N)")
        self.ax_force.legend()
        self.ax_force.grid(True)

        self.canvas_force.draw()
#endregion


class CarController:
    """
    Controller for the quarter car model.

    Responsibilities
    ----------------
    - Read parameters from GUI widgets
    - Solve the ODE system
    - Compute acceleration and forces
    - Compute SSE for optimization
    - Optimize k1, c1, k2 using Nelder-Mead
    - Update the view
    """

    def __init__(self, args):
        """
        Initialize the controller with GUI widgets and create model and view.

        Parameters
        ----------
        args : tuple
            (input_widgets, display_widgets)
        """
        self.input_widgets, self.display_widgets = args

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

        Parameters
        ----------
        X : array_like
            Current state vector.
        t : float
            Current time (s).

        Returns
        -------
        list
            Derivatives [x1dot, x1ddot, x2dot, x2ddot].
        """
        if t < self.model.tramp:
            y = self.model.ymag * (t / self.model.tramp)
        else:
            y = self.model.ymag

        x1 = X[0]
        x1dot = X[1]
        x2 = X[2]
        x2dot = X[3]

        x1ddot = (-self.model.c1 * (x1dot - x2dot)
                  - self.model.k1 * (x1 - x2)) / self.model.m1

        x2ddot = (self.model.c1 * (x1dot - x2dot)
                  + self.model.k1 * (x1 - x2)
                  - self.model.k2 * (x2 - y)) / self.model.m2

        return [x1dot, x1ddot, x2dot, x2ddot]

    def calculate(self, doCalc=True):
        """
        Read parameters from GUI, update model, and optionally run simulation.

        Parameters
        ----------
        doCalc : bool, optional
            If True, run the ODE solver and update SSE/plots.
        """
        self.model.m1 = float(self.le_m1.text())
        self.model.m2 = float(self.le_m2.text())
        self.model.c1 = float(self.le_c1.text())
        self.model.k1 = float(self.le_k1.text())
        self.model.k2 = float(self.le_k2.text())
        self.model.v = float(self.le_v.text())

        g = 9.81
        comp1_min = 0.0762
        comp1_max = 0.1524
        comp2_max = 0.0381
        comp2_min = 0.01905

        self.model.mink1 = self.model.m1 * g / comp1_max
        self.model.maxk1 = self.model.m1 * g / comp1_min
        self.model.mink2 = self.model.m1 * g / comp2_max
        self.model.maxk2 = self.model.m1 * g / comp2_min

        ymag = 6.0 / (12.0 * 3.3)
        self.model.ymag = ymag

        self.model.yangdeg = float(self.le_ang.text())
        self.model.tmax = float(self.le_tmax.text())

        if doCalc:
            self.doCalc()
            self.SSE((self.model.k1, self.model.c1, self.model.k2),
                     optimizing=False)
            self.view.updateView(self.model)

    def doCalc(self, doPlot=True, doAccel=True):
        """
        Solve the differential equations for the quarter car model.

        Parameters
        ----------
        doPlot : bool, optional
            If True, update the plots after solving.
        doAccel : bool, optional
            If True, compute acceleration.
        """
        v = 1000.0 * self.model.v / 3600.0
        self.model.angrad = self.model.yangdeg * math.pi / 180.0
        self.model.tramp = self.model.ymag / (math.sin(self.model.angrad) * v)

        self.model.t = np.linspace(0, self.model.tmax, 2000)
        ic = [0, 0, 0, 0]

        self.model.results = odeint(self.ode_system, ic, self.model.t)

        if doAccel:
            self.calcAccel()

        self.calcForces()

        if doPlot:
            self.doPlot()

    def calcAccel(self):
        """
        Calculate the acceleration in the vertical direction using
        finite differences.

        Returns
        -------
        bool
            True when acceleration has been computed.
        """
        N = len(self.model.t)
        self.model.accel = np.zeros(shape=N)
        vel = self.model.results[:, 1]

        for i in range(N):
            if i == N - 1:
                h = self.model.t[i] - self.model.t[i - 1]
                self.model.accel[i] = (vel[i] - vel[i - 1]) / (9.81 * h)
            else:
                h = self.model.t[i + 1] - self.model.t[i]
                self.model.accel[i] = (vel[i + 1] - vel[i]) / (9.81 * h)

        self.model.accelMax = self.model.accel.max()
        return True

    def calcForces(self):
        """
        Compute forces in suspension spring (k1), tire spring (k2),
        and damper (c1) as functions of time.
        """
        if self.model.results is None:
            return

        x1 = self.model.results[:, 0]
        x1dot = self.model.results[:, 1]
        x2 = self.model.results[:, 2]
        x2dot = self.model.results[:, 3]

        self.model.F_k1 = self.model.k1 * (x1 - x2)

        y = np.where(
            self.model.t < self.model.tramp,
            self.model.ymag * (self.model.t / self.model.tramp),
            self.model.ymag
        )
        self.model.F_k2 = self.model.k2 * (x2 - y)

        self.model.F_c1 = self.model.c1 * (x1dot - x2dot)

    def OptimizeSuspension(self):
        """
        Optimize the suspension parameters (k1, c1, k2) using Nelder-Mead.
        """
        self.calculate(doCalc=False)

        x0 = np.array([self.model.k1, self.model.c1, self.model.k2],
                      dtype=float)

        answer = minimize(self.SSE, x0, method='Nelder-Mead')

        self.model.k1, self.model.c1, self.model.k2 = answer.x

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
            If True, apply penalty terms.

        Returns
        -------
        float
            Sum of squared errors (with penalties if optimizing=True).
        """
        k1, c1, k2 = vals
        self.model.k1 = k1
        self.model.c1 = c1
        self.model.k2 = k2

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

        if optimizing:
            if k1 < self.model.mink1 or k1 > self.model.maxk1:
                SSE += 100.0
            if c1 < 10.0:
                SSE += 100.0
            if k2 < self.model.mink2 or k2 > self.model.maxk2:
                SSE += 100.0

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
    CLI entry point placeholder (GUI is launched from Car_app.py).
    """
    pass


if __name__ == '__main__':
    main()
