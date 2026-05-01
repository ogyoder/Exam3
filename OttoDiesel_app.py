# -*- coding: utf-8 -*-
from PyQt5 import QtWidgets as qtw
import sys

from OttoDiesel_GUI import Ui_Form
from Otto import ottoCycleController
from Diesel import dieselCycleController
from Dual import dualCycleController
from DualInputDialog import DualInputDialog




class OttoDieselApp(qtw.QWidget):
    def __init__(self):
        super().__init__()

        # Build UI
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        #  CREATE CONTROLLERS ONCE (this fixes T_high resetting to 1500)
        self.otto = ottoCycleController()
        self.diesel = dieselCycleController()
        self.dual = dualCycleController()



        #  Connect Calculate button
        self.ui.btn_Calculate.clicked.connect(self.calculate)

        self.show()

    def getWidgetList(self):
        """
        Returns the list of widgets in the correct order for the controllers.
        """
        return [
            self.ui.lbl_THigh, self.ui.lbl_TLow, self.ui.lbl_P0, self.ui.lbl_V0, self.ui.lbl_CR,
            self.ui.le_THigh, self.ui.le_TLow, self.ui.le_P0, self.ui.le_V0, self.ui.le_CR,
            self.ui.le_T1, self.ui.le_T2, self.ui.le_T3, self.ui.le_T4,
            self.ui.lbl_T1Units, self.ui.lbl_T2Units, self.ui.lbl_T3Units, self.ui.lbl_T4Units,
            self.ui.le_PowerStroke, self.ui.le_CompressionStroke, self.ui.le_HeatAdded, self.ui.le_Efficiency,
            self.ui.lbl_PowerStrokeUnits, self.ui.lbl_CompressionStrokeUnits, self.ui.lbl_HeatInUnits,
            self.ui.rdo_Metric, self.ui.cmb_Abcissa, self.ui.cmb_Ordinate,
            self.ui.chk_LogAbcissa, self.ui.chk_LogOrdinate,
            self.ui.ax, self.ui.canvas,
            self.ui.le_P3P2_hidden, self.ui.le_rc_hidden

        ]

    def calculate(self):
        cycle = self.ui.cmb_OttoDiesel.currentText()

        if cycle == "Otto":
            self.otto.setWidgets(self.getWidgetList())
            self.otto.calc()
            return

        if cycle == "Diesel":
            self.diesel.setWidgets(self.getWidgetList())
            self.diesel.calc()
            return

        if cycle == "Dual":
            dlg = DualInputDialog(self)
            if dlg.exec_() != qtw.QDialog.Accepted:
                return

            vals = dlg.getValues()
            if vals is None:
                return

            P3P2, rc = vals

            self.dual.setWidgets(self.getWidgetList())
            self.dual.view.popup_P3P2.setText(str(P3P2))
            self.dual.view.popup_rc.setText(str(rc))
            self.dual.calc()
            return


def main():
    app = qtw.QApplication(sys.argv)
    window = OttoDieselApp()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
