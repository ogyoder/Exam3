#region imports
from Truss_GUI import Ui_TrussStructuralDesign
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
from Truss_Classes import TrussController
import sys
#endregion


#region class definitions
class MainWindow(Ui_TrussStructuralDesign, qtw.QWidget):
    """
    Main application window for the truss GUI.

    Responsibilities
    ----------------
    - Wire GUI widgets to controller.
    - Handle high-level events (file open, zoom, mouse tracking).
    - Delegate all model/view work to the controller.
    """

    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # connect buttons and widgets
        self.btn_Open.clicked.connect(self.OpenFile)
        self.spnd_Zoom.valueChanged.connect(self.setZoom)

        # create controller and connect widgets
        self.controller = TrussController()
        self.controller.setDisplayWidgets(
            (self.te_DesignReport,
             self.le_LinkName,
             self.le_Node1Name,
             self.le_Node2Name,
             self.le_LinkLength,
             self.gv_Main)
        )

        # install event filter via controller (MVC-friendly)
        self.controller.installEventFilter(self)

        self.gv_Main.setMouseTracking(True)
        self.show()

    def setZoom(self):
        """
        Set the zoom level of the graphics view based on the spin box value.
        """
        self.gv_Main.resetTransform()
        self.gv_Main.scale(self.spnd_Zoom.value(), self.spnd_Zoom.value())

    def eventFilter(self, obj, event):
        """
        Override the default eventFilter of the widget.

        Parameters
        ----------
        obj : QObject
            Object on which the event occurred.
        event : QEvent
            The event itself.

        Returns
        -------
        bool
            Result of the parent eventFilter.
        """
        # All scene access goes through the controller (no direct view calls)
        if obj == self.controller.getScene():
            et = event.type()
            if et == qtc.QEvent.GraphicsSceneMouseMove:
                scenePos = event.scenePos()
                strScene = "Mouse Position: x = {}, y = {}".format(
                    round(scenePos.x(), 2),
                    round(-scenePos.y(), 2)
                )

                # item under mouse
                s = self.controller.sceneItemAt(
                    scenePos, self.gv_Main.transform()
                )
                if s is not None and s.data(0) is not None:
                    strScene += ' (' + s.data(0) + ')'

                # list of items under mouse, include link names if present
                items = self.controller.sceneItemsAt(event.scenePos())
                item_names = [
                    item.name if hasattr(item, 'name') else None
                    for item in items
                ]
                for i in item_names:
                    strScene += ', ' + (i if i is not None else 'none')

                self.lbl_MousePos.setText(strScene)

            if et == qtc.QEvent.GraphicsSceneWheel:
                if event.delta() > 0:
                    self.spnd_Zoom.stepUp()
                else:
                    self.spnd_Zoom.stepDown()

            if et == qtc.QEvent.ToolTip:
                # let default tooltip handling occur
                pass

        return super(MainWindow, self).eventFilter(obj, event)

    def OpenFile(self):
        """
        Open a truss input file, read its contents, and pass to the controller.
        """
        filename = qtw.QFileDialog.getOpenFileName()[0]
        if len(filename) == 0:
            return
        self.te_Path.setText(filename)
        with open(filename, 'r') as file:
            data = file.readlines()
        self.controller.ImportFromFile(data)
#endregion


#region function definitions
def Main():
    """
    Entry point for the truss application.
    """
    app = qtw.QApplication(sys.argv)
    mw = MainWindow()
    sys.exit(app.exec())
#endregion


#region function calls
if __name__ == "__main__":
    Main()
#endregion
