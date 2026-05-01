
#region imports
from Air import *
from matplotlib import pyplot as plt
from PyQt5 import QtWidgets as qtw
import numpy as np
from copy import deepcopy as dc
import sys

#endregion


# ======================================================================
#                           DUAL CYCLE MODEL
# ======================================================================

class dualCycleModel():
    """
    Air-standard Dual cycle model using ideal-gas air.

    The Dual cycle consists of five internally reversible processes:
        1. Isentropic compression: 1 → 2
        2. Constant-volume heat addition: 2 → 3 (P3/P2 specified)
        3. Constant-pressure heat addition: 3 → 4 (cutoff ratio r_c)
        4. Isentropic expansion: 4 → 5
        5. Constant-volume heat rejection: 5 → 1

    Parameters
    ----------
    p_initial : float
        Initial pressure at state 1 (Pa)
    v_cylinder : float
        Cylinder volume at state 1 (m³)
    t_initial : float
        Initial temperature at state 1 (K)
    p3p2 : float
        Pressure ratio P3/P2 during constant-volume heat addition
    cutoff : float
        Cutoff ratio r_c = v4/v3 during constant-pressure heat addition
    ratio : float
        Compression ratio r = v1/v2
    """

    def __init__(self, p_initial=1e5, v_cylinder=3e-3, t_initial=300,
                 p3p2=1.5, cutoff=1.2, ratio=18.0,
                 name='Air Standard Dual Cycle'):

        self.units = units()
        self.units.SI = False

        self.air = air()
        self.air.set(P=p_initial, T=t_initial)

        self.p_initial = p_initial
        self.T_initial = t_initial
        self.V_Cylinder = v_cylinder
        self.P3P2 = p3p2
        self.Cutoff = cutoff
        self.Ratio = ratio
        self.name = name

        # number of moles
        self.air.n = self.V_Cylinder / self.air.State.v
        self.air.m = self.air.n * self.air.MW

        # --- State 1 ---
        self.State1 = self.air.set(P=self.p_initial, T=self.T_initial,
                                   name='State 1 - BDC')

        # --- State 2: isentropic compression ---
        self.State2 = self.air.set(v=self.State1.v / self.Ratio,
                                   s=self.State1.s,
                                   name='State 2 - TDC')

        # --- State 3: constant-volume heat addition ---
        self.State3 = self.air.set(P=self.State2.P * self.P3P2,
                                   v=self.State2.v,
                                   name='State 3 - CV Heat Add')

        # --- State 4: constant-pressure heat addition ---
        self.State4 = self.air.set(P=self.State3.P,
                                   v=self.State3.v * self.Cutoff,
                                   name='State 4 - CP Heat Add')

        # --- State 5: isentropic expansion ---
        self.State5 = self.air.set(v=self.State1.v,
                                   s=self.State4.s,
                                   name='State 5 - BDC')

        # --- Work and heat (per mole) ---
        self.W_Compression = self.State2.u - self.State1.u
        self.W_Power = (self.State3.u - self.State5.u +
                        self.State3.P * (self.State4.v - self.State3.v))
        self.Q_In = ((self.State3.h - self.State2.h) +
                     (self.State4.h - self.State3.h))
        self.Q_Out = self.State5.u - self.State1.u

        self.W_Cycle = self.W_Power - self.W_Compression
        self.Eff = 100.0 * self.W_Cycle / self.Q_In

        self.upperCurve = StateDataForPlotting()
        self.lowerCurve = StateDataForPlotting()
        self.calculated = False
        self.cycleType = 'dual'

    def getSI(self):
        """Returns True if SI units are selected."""
        return self.units.SI



# ======================================================================
#                         DUAL CYCLE CONTROLLER
# ======================================================================

class dualCycleController():
    """
    Controller for the Dual cycle.
    Handles:
        - Reading GUI inputs
        - Updating the model
        - Building plotting data
        - Updating the view
    """

    def __init__(self, model=None, ax=None):
        self.model = dualCycleModel() if model is None else model
        self.view = dualCycleView()
        self.view.ax = ax

    def calc(self):
        """
        Reads GUI inputs and popup values, then runs the Dual cycle.
        """

        # --- Read main GUI inputs ---
        T0 = float(self.view.le_TLow.text())
        P0 = float(self.view.le_P0.text())
        V0 = float(self.view.le_V0.text())
        CR = float(self.view.le_CR.text())
        metric = self.view.rdo_Metric.isChecked()

        # --- Read popup values (now guaranteed to exist) ---
        p3p2 = float(self.view.popup_P3P2.text())
        cutoff = float(self.view.popup_rc.text())

        # --- Run the model ---
        self.set(T_0=T0, P_0=P0, V_0=V0,
                 ratio=CR, p3p2=p3p2, cutoff=cutoff,
                 SI=metric)

    # --------------------------------------------------------------
    # Called by GUI after popup dialog returns P3/P2 and r_c
    # --------------------------------------------------------------
    def set(self, T_0, P_0, V_0, ratio, p3p2, cutoff, SI=True):
        """
        Updates the Dual cycle model using GUI inputs and popup values.

        Parameters
        ----------
        T_0 : float
            Initial temperature (R or K)
        P_0 : float
            Initial pressure (atm or Pa)
        V_0 : float
            Initial volume (ft³ or m³)
        ratio : float
            Compression ratio r = v1/v2
        p3p2 : float
            Pressure ratio P3/P2
        cutoff : float
            Cutoff ratio r_c = v4/v3
        SI : bool
            True if SI units, False if English
        """

        self.model.units.set(SI=SI)
        U = self.model.units

        # Convert to SI molar basis
        self.model.T_initial = T_0 if SI else T_0 / U.CF_T
        self.model.p_initial = P_0 if SI else P_0 / U.CF_P
        self.model.V_Cylinder = V_0 if SI else V_0 / U.CF_V
        self.model.Ratio = ratio
        self.model.P3P2 = p3p2
        self.model.Cutoff = cutoff

        a = self.model.air

        # --- State 1 ---
        self.model.State1 = a.set(P=self.model.p_initial,
                                  T=self.model.T_initial,
                                  name='State 1 - BDC')

        # --- State 2 ---
        self.model.State2 = a.set(v=self.model.State1.v / self.model.Ratio,
                                  s=self.model.State1.s,
                                  name='State 2 - TDC')

        # --- State 3 ---
        self.model.State3 = a.set(P=self.model.State2.P * self.model.P3P2,
                                  v=self.model.State2.v,
                                  name='State 3 - CV Heat Add')

        # --- State 4 ---
        self.model.State4 = a.set(P=self.model.State3.P,
                                  v=self.model.State3.v * self.model.Cutoff,
                                  name='State 4 - CP Heat Add')

        # --- State 5 ---
        self.model.State5 = a.set(v=self.model.State1.v,
                                  s=self.model.State4.s,
                                  name='State 5 - BDC')

        # Update moles
        a.n = self.model.V_Cylinder / a.State.v
        a.m = a.n * a.MW

        # Work and heat
        self.model.W_Compression = self.model.State2.u - self.model.State1.u
        self.model.W_Power = (self.model.State3.u - self.model.State5.u +
                              self.model.State3.P *
                              (self.model.State4.v - self.model.State3.v))
        self.model.Q_In = ((self.model.State3.h - self.model.State2.h) +
                           (self.model.State4.h - self.model.State3.h))
        self.model.Q_Out = self.model.State5.u - self.model.State1.u
        self.model.W_Cycle = self.model.W_Power - self.model.W_Compression
        self.model.Eff = 100.0 * self.model.W_Cycle / self.model.Q_In

        self.model.calculated = True

        self.buildDataForPlotting()
        self.updateView()

    # --------------------------------------------------------------
    def buildDataForPlotting(self):
        """Builds the upper and lower curves for plotting."""
        self.model.upperCurve.clear()
        self.model.lowerCurve.clear()

        a = air()

        # 1 → 2 (isentropic compression)
        DeltaV = np.linspace(self.model.State1.v, self.model.State2.v, 30)
        for v in DeltaV:
            state = a.set(v=v, s=self.model.State1.s)
            self.model.lowerCurve.add((state.T, state.P, state.u,
                                       state.h, state.s, state.v))

        # 2 → 3 (constant volume)
        DeltaT = np.linspace(self.model.State2.T, self.model.State3.T, 30)
        for T in DeltaT:
            state = a.set(T=T, v=self.model.State2.v)
            self.model.upperCurve.add((state.T, state.P, state.u,
                                       state.h, state.s, state.v))

        # 3 → 4 (constant pressure)
        DeltaV = np.linspace(self.model.State3.v, self.model.State4.v, 30)
        for v in DeltaV:
            state = a.set(P=self.model.State3.P, v=v)
            self.model.upperCurve.add((state.T, state.P, state.u,
                                       state.h, state.s, state.v))

        # 4 → 5 (isentropic expansion)
        DeltaV = np.linspace(self.model.State4.v, self.model.State5.v, 30)
        for v in DeltaV:
            state = a.set(v=v, s=self.model.State4.s)
            self.model.upperCurve.add((state.T, state.P, state.u,
                                       state.h, state.s, state.v))

        # 5 → 1 (constant volume)
        DeltaT = np.linspace(self.model.State5.T, self.model.State1.T, 30)
        for T in DeltaT:
            state = a.set(T=T, v=self.model.State5.v)
            self.model.upperCurve.add((state.T, state.P, state.u,
                                       state.h, state.s, state.v))

    # --------------------------------------------------------------
    def plot_cycle_XY(self, X='s', Y='T', logx=False, logy=False,
                      mass=False, total=False):
        self.view.plot_cycle_XY(self.model, X=X, Y=Y,
                                logx=logx, logy=logy,
                                mass=mass, total=total)

    def print_summary(self):
        self.view.print_summary(self.model)

    def get_summary(self):
        return self.view.get_summary(self.model)

    def setWidgets(self, w=None):
        (
            self.view.lbl_THigh, self.view.lbl_TLow, self.view.lbl_P0,
            self.view.lbl_V0, self.view.lbl_CR,
            self.view.le_THigh, self.view.le_TLow, self.view.le_P0,
            self.view.le_V0, self.view.le_CR,
            self.view.le_T1, self.view.le_T2, self.view.le_T3,
            self.view.le_T4, self.view.lbl_T1Units, self.view.lbl_T2Units,
            self.view.lbl_T3Units, self.view.lbl_T4Units,
            self.view.le_PowerStroke, self.view.le_CompressionStroke,
            self.view.le_HeatAdded, self.view.le_Efficiency,
            self.view.lbl_PowerStrokeUnits,
            self.view.lbl_CompressionStrokeUnits,
            self.view.lbl_HeatInUnits,
            self.view.rdo_Metric, self.view.cmb_Abcissa,
            self.view.cmb_Ordinate, self.view.chk_LogAbcissa,
            self.view.chk_LogOrdinate, self.view.ax,
            self.view.canvas,
            self.view.popup_P3P2,  # <-- NEW
            self.view.popup_rc  # <-- NEW
        ) = w

    def updateView(self):
        self.view.updateView(cycle=self.model)



# ======================================================================
#                           DUAL CYCLE VIEW
# ======================================================================

class dualCycleView():
    """
    View class for the Dual cycle.
    Handles:
        - Plotting
        - Updating GUI widgets
        - Displaying results
    """

    def __init__(self):
        # placeholders; real widgets assigned via setWidgets()
        self.lbl_THigh = qtw.QLabel()
        self.lbl_TLow = qtw.QLabel()
        self.lbl_P0 = qtw.QLabel()
        self.lbl_V0 = qtw.QLabel()
        self.lbl_CR = qtw.QLabel()
        self.le_THigh = qtw.QLineEdit()
        self.le_TLow = qtw.QLineEdit()
        self.le_P0 = qtw.QLineEdit()
        self.le_V0 = qtw.QLineEdit()
        self.le_CR = qtw.QLineEdit()
        self.le_T1 = qtw.QLineEdit()
        self.le_T2 = qtw.QLineEdit()
        self.le_T3 = qtw.QLineEdit()
        self.le_T4 = qtw.QLineEdit()
        self.lbl_T1Units = qtw.QLabel()
        self.lbl_T2Units = qtw.QLabel()
        self.lbl_T3Units = qtw.QLabel()
        self.lbl_T4Units = qtw.QLabel()
        self.le_Efficiency = qtw.QLineEdit()
        self.le_PowerStroke = qtw.QLineEdit()
        self.le_CompressionStroke = qtw.QLineEdit()
        self.le_HeatAdded = qtw.QLineEdit()
        self.lbl_PowerStrokeUnits = qtw.QLabel()
        self.lbl_CompressionStrokeUnits = qtw.QLabel()
        self.lbl_HeatInUnits = qtw.QLabel()
        self.rdo_Metric = qtw.QRadioButton()
        self.cmb_Abcissa = qtw.QComboBox()
        self.cmb_Ordinate = qtw.QComboBox()
        self.chk_LogAbcissa = qtw.QCheckBox()
        self.chk_LogOrdinate = qtw.QCheckBox()
        # These will be assigned by setWidgets()
        self.popup_P3P2 = None
        self.popup_rc = None

        self.canvas = None
        self.ax = None

    # --------------------------------------------------------------
    def updateView(self, cycle):
        cycle.units.set(SI=self.rdo_Metric.isChecked())

        if cycle.calculated:
            self.plot_cycle_XY(cycle,
                               X=self.cmb_Abcissa.currentText(),
                               Y=self.cmb_Ordinate.currentText(),
                               logx=self.chk_LogAbcissa.isChecked(),
                               logy=self.chk_LogOrdinate.isChecked(),
                               mass=False, total=True)
            self.updateDisplayWidgets(Model=cycle)

    # --------------------------------------------------------------
    def print_summary(self, cycle):
        print("Cycle Summary for:", cycle.name)
        print("\tEfficiency: {:0.3f}%".format(cycle.Eff))
        print("\tPower Stroke: {:0.3f} kJ/kg".format(cycle.W_Power))
        print("\tCompression Stroke: {:0.3f} kJ/kg".format(cycle.W_Compression))
        print("\tHeat Added: {:0.3f} kJ/kg".format(cycle.Q_In))
        cycle.State1.print()
        cycle.State2.print()
        cycle.State3.print()
        cycle.State4.print()
        cycle.State5.print()

    def get_summary(self, cycle):
        s = r"Summary:"
        s += "\nEfficiency: {:0.2f}%".format(cycle.Eff)
        s += "\nW_cycle: {:0.2f} kJ/kg".format(cycle.W_Cycle)
        s += "\nQ_in: {:0.2f} kJ/kg".format(cycle.Q_In)
        return s

    # --------------------------------------------------------------
    def convertDataCol(self, cycle, data=None, colName='T',
                       mass=False, total=False):
        UC = cycle.units
        n = cycle.air.n
        MW = cycle.air.MW

        TCF = 1.0 if UC.SI else UC.CF_T
        PCF = 1.0 if UC.SI else UC.CF_P
        hCF = 1.0 if UC.SI else UC.CF_e
        uCF = 1.0 if UC.SI else UC.CF_e
        sCF = 1.0 if UC.SI else UC.CF_s
        vCF = 1.0 if UC.SI else UC.CF_v
        nCF = 1.0 if UC.SI else UC.CF_n

        if mass:
            hCF /= MW
            uCF /= MW
            sCF /= MW
            vCF /= MW
        elif total:
            hCF *= n * nCF
            uCF *= n * nCF
            sCF *= n * nCF
            vCF *= n * nCF

        w = colName.lower()
        if w == 't':
            return [T * TCF for T in data]
        if w == 'h':
            return [h * hCF for h in data]
        if w == 'u':
            return [u * uCF for u in data]
        if w == 's':
            return [s * sCF for s in data]
        if w == 'v':
            return [v * vCF for v in data]
        if w == 'p':
            return [P * PCF for P in data]
        return data

    # --------------------------------------------------------------
    def plot_cycle_XY(self, cycle, X='s', Y='T',
                      logx=False, logy=False,
                      mass=False, total=False):

        if X == Y:
            return

        QTPlotting = True
        if self.ax is None:
            self.ax = plt.subplot()
            QTPlotting = False

        ax = self.ax
        ax.clear()
        ax.set_xscale('log' if logx else 'linear')
        ax.set_yscale('log' if logy else 'linear')

        # lower curve
        X_L = self.convertDataCol(cycle,
                                  data=cycle.lowerCurve.getDataCol(X),
                                  colName=X, mass=mass, total=total)
        Y_L = self.convertDataCol(cycle,
                                  data=cycle.lowerCurve.getDataCol(Y),
                                  colName=Y, mass=mass, total=total)
        ax.plot(X_L, Y_L, color='k')

        # upper curve
        X_U = self.convertDataCol(cycle,
                                  data=cycle.upperCurve.getDataCol(X),
                                  colName=X, mass=mass, total=total)
        # upper curve (continued)
        Y_U = self.convertDataCol(cycle,
                                  data=cycle.upperCurve.getDataCol(Y),
                                  colName=Y, mass=mass, total=total)
        ax.plot(X_U, Y_U, color='g')

        # axis labels
        cycle.units.setPlotUnits(SI=cycle.units.SI, mass=mass, total=total)
        ax.set_ylabel(cycle.lowerCurve.getAxisLabel(Y, Units=cycle.units),
                      fontsize='large')
        ax.set_xlabel(cycle.lowerCurve.getAxisLabel(X, Units=cycle.units),
                      fontsize='large')

        # title
        cycle.name = 'Dual Cycle'
        ax.set_title(cycle.name, fontsize='large')

        # ticks
        ax.tick_params(axis='both', which='both', direction='in',
                       top=True, right=True, labelsize='large')

        # plot states 1–5
        for st in [cycle.State1, cycle.State2, cycle.State3,
                   cycle.State4, cycle.State5]:
            state = dc(st)
            state.ConvertStateData(SI=cycle.getSI(), Units=cycle.units,
                                   n=cycle.air.n, MW=cycle.air.MW,
                                   mass=mass, total=total)
            ax.plot(state.getVal(X), state.getVal(Y),
                    marker='o', markerfacecolor='w',
                    markeredgecolor='k')

        if QTPlotting:
            self.canvas.draw()
        else:
            plt.show()

    # --------------------------------------------------------------
    def updateDisplayWidgets(self, Model=None):
        """
        Updates the GUI line edits and labels with the current model data.
        """
        U = Model.units
        SI = U.SI

        self.lbl_THigh.setText('P3/P2')
        self.lbl_TLow.setText('T Low ({})'.format(U.TUnits))
        self.lbl_P0.setText('P0 ({})'.format(U.PUnits))
        self.lbl_V0.setText('V0 ({})'.format(U.VUnits))
        self.lbl_CR.setText('Compression Ratio')

        self.lbl_T1Units.setText(U.TUnits)
        self.lbl_T2Units.setText(U.TUnits)
        self.lbl_T3Units.setText(U.TUnits)
        self.lbl_T4Units.setText(U.TUnits)

        if Model.calculated:
            CFE = 1.0 if SI else U.CF_E
            CFP = 1.0 if SI else U.CF_P
            CFV = 1.0 if SI else U.CF_V

            # input fields
            self.le_TLow.setText('{:0.2f}'.format(
                Model.T_initial if SI else U.T_KtoR(Model.T_initial)))
            self.le_THigh.setText('{:0.2f}'.format(Model.P3P2))
            self.le_P0.setText('{:0.2f}'.format(Model.p_initial * CFP))
            self.le_V0.setText('{:0.4f}'.format(Model.V_Cylinder * CFV))
            self.le_CR.setText('{:0.2f}'.format(Model.Ratio))

            # state temperatures
            self.le_T1.setText('{:0.2f}'.format(
                Model.State1.T if SI else U.T_KtoR(Model.State1.T)))
            self.le_T2.setText('{:0.2f}'.format(
                Model.State2.T if SI else U.T_KtoR(Model.State2.T)))
            self.le_T3.setText('{:0.2f}'.format(
                Model.State3.T if SI else U.T_KtoR(Model.State3.T)))
            self.le_T4.setText('{:0.2f}'.format(
                Model.State4.T if SI else U.T_KtoR(Model.State4.T)))

            # cycle results
            self.le_Efficiency.setText('{:0.3f}'.format(Model.Eff))
            self.le_PowerStroke.setText('{:0.3f}'.format(
                Model.air.n * Model.W_Power * CFE))
            self.le_CompressionStroke.setText('{:0.3f}'.format(
                Model.air.n * Model.W_Compression * CFE))
            self.le_HeatAdded.setText('{:0.3f}'.format(
                Model.air.n * Model.Q_In * CFE))

            self.lbl_PowerStrokeUnits.setText(U.EUnits)
            self.lbl_CompressionStrokeUnits.setText(U.EUnits)
            self.lbl_HeatInUnits.setText(U.EUnits)

        Model.units.changed = False


# ======================================================================
#                               MAIN TEST
# ======================================================================

def main():
    """
    Simple command-line test of the Dual cycle model and plotting.
    """
    dc = dualCycleController()
    dc.set(T_0=540.0, P_0=1.0, V_0=0.02,
           ratio=18.0, p3p2=1.5, cutoff=1.2, SI=False)
    dc.plot_cycle_XY(X='v', Y='P', total=True)
    dc.print_summary()


if __name__ == "__main__":
    app = qtw.QApplication(sys.argv)
    main()
