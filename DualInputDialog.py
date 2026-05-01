#region imports
from PyQt5 import QtWidgets as qtw
#endregion


class DualInputDialog(qtw.QDialog):
    """
    Popup dialog for collecting Dual cycle parameters:
        - P3/P2 (pressure ratio during constant-volume heat addition)
        - r_c   (cutoff ratio during constant-pressure heat addition)

    Both fields start blank by default, per user specification.

    Returns
    -------
    tuple or None
        (P3P2, r_c) as floats if user presses OK,
        None if user presses Cancel.
    """

    def applyToController(self, controller):
        vals = self.getValues()
        if vals is None:
            return False
        P3P2, rc = vals
        controller.view.popup_P3P2.setText(str(P3P2))
        controller.view.popup_rc.setText(str(rc))
        return True

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Dual Cycle Parameters")
        self.setMinimumWidth(300)

        # --- Widgets ---
        self.lbl_p3p2 = qtw.QLabel("P3/P2:")
        self.lbl_rc = qtw.QLabel("Cutoff ratio r_c:")

        self.le_p3p2 = qtw.QLineEdit()
        self.le_rc = qtw.QLineEdit()

        # Buttons
        self.btn_ok = qtw.QPushButton("OK")
        self.btn_cancel = qtw.QPushButton("Cancel")

        # --- Layout ---
        form_layout = qtw.QFormLayout()
        form_layout.addRow(self.lbl_p3p2, self.le_p3p2)
        form_layout.addRow(self.lbl_rc, self.le_rc)

        btn_layout = qtw.QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)

        main_layout = qtw.QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.addLayout(btn_layout)

        self.setLayout(main_layout)

        # --- Connections ---
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

    # --------------------------------------------------------------
    # Public method to retrieve validated inputs
    # --------------------------------------------------------------
    def getValues(self):
        """
        Validates and returns the user-entered Dual cycle parameters.

        Returns
        -------
        tuple or None
            (P3P2, r_c) as floats if valid,
            None if invalid or canceled.
        """
        try:
            P3P2 = float(self.le_p3p2.text())
            rc = float(self.le_rc.text())

            if P3P2 <= 0 or rc <= 0:
                raise ValueError

            return (P3P2, rc)

        except ValueError:
            qtw.QMessageBox.warning(
                self,
                "Invalid Input",
                "Both P3/P2 and r_c must be positive numbers."
            )
            return None
