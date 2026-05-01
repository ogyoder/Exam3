#region Imports
"""
All required imports for GUI, numerical computation, and plotting.
Functions are imported rather than copied to maintain modularity.
"""

import sys
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
#endregion


#region Model
class TakeoffModel:
    """
    Model class responsible for computing takeoff distance S_TO
    using the provided aerodynamic equations.

    Attributes:
        rho (float): Air density (slug/ft^3)
        S (float): Wing area (ft^2)
        CLmax (float): Maximum lift coefficient
        CD (float): Drag coefficient
        g_c (float): Gravitational constant conversion factor
    """

    def __init__(self):
        """Initialize model constants used in all calculations."""
        self.rho = 0.002377
        self.S = 1000
        self.CLmax = 2.4
        self.CD = 0.0279
        self.g_c = 32.174

    def compute_stall_speed(self, weight):
        """
        Compute stall speed V_stall.

        Args:
            weight (float): Aircraft weight (lb)

        Returns:
            float: Stall speed (ft/s)
        """
        return np.sqrt(weight / (0.5 * self.rho * self.S * self.CLmax))

    def compute_takeoff_speed(self, V_stall):
        """
        Compute takeoff speed V_TO.

        Args:
            V_stall (float): Stall speed (ft/s)

        Returns:
            float: Takeoff speed (ft/s)
        """
        return 1.2 * V_stall

    def compute_A(self, thrust, weight):
        """
        Compute constant A = g_c * (Thrust / Weight).

        Args:
            thrust (float): Engine thrust (lb)
            weight (float): Aircraft weight (lb)

        Returns:
            float: A constant
        """
        return self.g_c * (thrust / weight)

    def compute_B(self, weight):
        """
        Compute constant B = (g_c / Weight) * [0.5 * rho * S * CD].

        Args:
            weight (float): Aircraft weight (lb)

        Returns:
            float: B constant
        """
        return (self.g_c / weight) * (0.5 * self.rho * self.S * self.CD)

    def compute_takeoff_distance(self, thrust, weight):
        """
        Compute takeoff distance S_TO using numerical integration.

        Args:
            thrust (float): Engine thrust (lb)
            weight (float): Aircraft weight (lb)

        Returns:
            float: Takeoff distance (ft)
        """
        # Step 1: Compute speeds
        V_stall = self.compute_stall_speed(weight)
        V_TO = self.compute_takeoff_speed(V_stall)

        # Step 2: Compute constants
        A = self.compute_A(thrust, weight)
        B = self.compute_B(weight)

        # Step 3: Numerical integration of V / (A - B*V^2)
        V_vals = np.linspace(0.1, V_TO, 5000)
        integrand = V_vals / (A - B * V_vals**2)

        return np.trapezoid(integrand, V_vals)
#endregion


#region View
class TakeoffView(QWidget):
    """
    View class responsible for GUI layout and displaying the plot.

    Provides:
        - Line edits for weight and thrust
        - Calculate button
        - Embedded matplotlib figure
    """

    def __init__(self):
        """Initialize GUI components and layout."""
        super().__init__()

        # --- Input fields ---
        self.weight_label = QLabel("Weight (lb):")
        self.weight_input = QLineEdit()

        self.thrust_label = QLabel("Thrust (lb):")
        self.thrust_input = QLineEdit()

        # --- Button ---
        self.calc_button = QPushButton("Calculate")

        # --- Plot area ---
        self.figure = Figure(figsize=(6, 4))
        self.canvas = FigureCanvas(self.figure)

        # --- Layout ---
        input_layout = QHBoxLayout()
        input_layout.addWidget(self.weight_label)
        input_layout.addWidget(self.weight_input)
        input_layout.addWidget(self.thrust_label)
        input_layout.addWidget(self.thrust_input)

        main_layout = QVBoxLayout()
        main_layout.addLayout(input_layout)
        main_layout.addWidget(self.calc_button)
        main_layout.addWidget(self.canvas)

        self.setLayout(main_layout)
        self.setWindowTitle("Takeoff Distance Calculator")
#endregion


#region Controller
class TakeoffController:
    """
    Controller class connecting the GUI (View) with the computation (Model).

    Handles:
        - Reading user input
        - Calling model computations
        - Updating the plot
    """

    def __init__(self, model, view):
        """
        Constructor for the controller.

        Args:
            model (TakeoffModel): The computational model
            view (TakeoffView): The GUI view
        """
        self.model = model
        self.view = view

        # Connect button to calculation method
        self.view.calc_button.clicked.connect(self.update_plot)

    def update_plot(self):
        """
        Read inputs, compute takeoff distances for three weights,
        and update the matplotlib graph.
        """
        # Step 1: Read user inputs
        thrust = float(self.view.thrust_input.text())
        weight = float(self.view.weight_input.text())

        # Step 2: Define weight variations
        weights = [weight - 10000, weight, weight + 10000]
        labels = ["W - 10,000", "W", "W + 10,000"]

        # Step 3: Thrust sweep for plotting
        thrust_range = np.linspace(2000, 30000, 60)

        # Step 4: Clear previous plot
        ax = self.view.figure.clear()
        ax = self.view.figure.add_subplot(111)

        # Step 5: Plot three curves
        for w, label in zip(weights, labels):
            STO_vals = [self.model.compute_takeoff_distance(T, w) for T in thrust_range]
            ax.plot(thrust_range, STO_vals, label=label)

        # Step 6: Compute and mark the specific point
        STO_point = self.model.compute_takeoff_distance(thrust, weight)
        ax.plot(thrust, STO_point, 'ro', markersize=8)

        # Step 7: Final plot formatting
        ax.set_xlabel("Thrust (lb)")
        ax.set_ylabel("Takeoff Distance S_TO (ft)")
        ax.set_title("Takeoff Distance vs Thrust")
        ax.legend()
        ax.grid(True)

        self.view.canvas.draw()
#endregion


#region Main
def main():
    """
    Main function that initializes the MVC components and starts the GUI.
    """
    app = QApplication(sys.argv)

    model = TakeoffModel()
    view = TakeoffView()
    controller = TakeoffController(model, view)

    view.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
#endregion
