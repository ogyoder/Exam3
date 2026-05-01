#region imports
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg
from GraphicsView_App import RigidLink, RigidPivotPoint
#endregion


#region helper classes
class Position:
    """
    A simple 3D position/vector class with basic vector arithmetic.

    Parameters
    ----------
    pos : tuple[float, float, float] | None
        Optional tuple (x, y, z).
    x, y, z : float | None
        Optional explicit coordinates. If provided, they override `pos`.

    Attributes
    ----------
    x, y, z : float
        Cartesian coordinates of the position.
    """

    def __init__(self, pos=None, x=None, y=None, z=None):
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

        if pos is not None:
            self.x, self.y, self.z = pos

        self.x = x if x is not None else self.x
        self.y = y if y is not None else self.y
        self.z = z if z is not None else self.z

    # region operator overloads
    def __eq__(self, other):
        return (self.x == other.x) and (self.y == other.y) and (self.z == other.z)

    def __add__(self, other):
        return Position((self.x + other.x, self.y + other.y, self.z + other.z))

    def __iadd__(self, other):
        if type(other) in (float, int):
            self.x += other
            self.y += other
            self.z += other
        elif isinstance(other, Position):
            self.x += other.x
            self.y += other.y
            self.z += other.z
        return self

    def __sub__(self, other):
        return Position((self.x - other.x, self.y - other.y, self.z - other.z))

    def __isub__(self, other):
        if type(other) in (float, int):
            self.x -= other
            self.y -= other
            self.z -= other
        elif isinstance(other, Position):
            self.x -= other.x
            self.y -= other.y
            self.z -= other.z
        return self

    def __mul__(self, other):
        if type(other) in (float, int):
            return Position((self.x * other, self.y * other, self.z * other))
        if isinstance(other, Position):
            return Position((self.x * other.x, self.y * other.y, self.z * other.z))

    def __rmul__(self, other):
        return self * other

    def __imul__(self, other):
        if type(other) in (float, int):
            self.x *= other
            self.y *= other
            self.z *= other
        return self

    def __truediv__(self, other):
        if type(other) in (float, int):
            return Position((self.x / other, self.y / other, self.z / other))

    def __idiv__(self, other):
        if type(other) in (float, int):
            self.x /= other
            self.y /= other
            self.z /= other
        return self
    # endregion

    def set(self, strXYZ=None, tupXYZ=None):
        """
        Set the position from a string '(x,y,z)' or a tuple.

        Parameters
        ----------
        strXYZ : str | None
            String of the form '(x,y,z)'.
        tupXYZ : tuple[float, float, float] | None
            Tuple (x, y, z).
        """
        if strXYZ is not None:
            cells = strXYZ.replace('(', '').replace(')', '').strip().split(',')
            x, y, z = float(cells[0]), float(cells[1]), float(cells[2])
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)
        elif tupXYZ is not None:
            x, y, z = tupXYZ
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)

    def getTup(self):
        """
        Returns
        -------
        tuple[float, float, float]
            (x, y, z) as a tuple.
        """
        return (self.x, self.y, self.z)

    def getStr(self, nPlaces=3):
        """
        Returns
        -------
        str
            String representation of the position with rounding.
        """
        return '{}, {}, {}'.format(round(self.x, nPlaces),
                                   round(self.y, nPlaces),
                                   round(self.z, nPlaces))

    def mag(self):
        """
        Returns
        -------
        float
            Magnitude of the vector.
        """
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def normalize(self):
        """
        Normalize the vector to unit length in-place.
        """
        l = self.mag()
        if l <= 0.0:
            return
        self.__idiv__(l)

    def getAngleRad(self):
        """
        Get the angle of the position relative to the origin in the x-y plane.

        Returns
        -------
        float
            Angle in radians in the x-y plane.
        """
        l = self.mag()
        if l <= 0.0:
            return 0.0
        if self.y >= 0.0:
            return math.acos(self.x / l)
        return 2.0 * math.pi - math.acos(self.x / l)

    def getAngleDeg(self):
        """
        Get the angle of the position relative to the origin in the x-y plane.

        Returns
        -------
        float
            Angle in degrees in the x-y plane.
        """
        return 180.0 / math.pi * self.getAngleRad()


class Rectangle:
    """
    Simple rectangle helper for bounding the truss.

    Parameters
    ----------
    top, left, bottom, right : float | None
        Rectangle boundaries.
    """

    def __init__(self, top=None, left=None, bottom=None, right=None):
        self.top = 0 if top is None else top
        self.left = 0 if left is None else left
        self.bottom = 0 if bottom is None else bottom
        self.right = 0 if right is None else right

    def height(self):
        """
        Returns
        -------
        float
            Height of the rectangle.
        """
        return self.top - self.bottom

    def width(self):
        """
        Returns
        -------
        float
            Width of the rectangle.
        """
        return self.right - self.left

    def centerY(self):
        """
        Returns
        -------
        float
            Y-coordinate of the rectangle center.
        """
        return self.bottom + self.height() / 2.0

    def centerX(self):
        """
        Returns
        -------
        float
            X-coordinate of the rectangle center.
        """
        return self.left + self.width() / 2.0


class Material:
    """
    Material properties for the truss or links.

    Parameters
    ----------
    uts : float | None
        Ultimate tensile strength (e.g., ksi).
    ys : float | None
        Yield strength (e.g., ksi).
    modulus : float | None
        Modulus of elasticity (e.g., Mpsi).
    staticFactor : float | None
        Static factor of safety.
    """

    def __init__(self, uts=None, ys=None, modulus=None, staticFactor=None):
        self.uts = uts
        self.ys = ys
        self.E = modulus
        self.staticFactor = staticFactor
#endregion


#region model classes
class Node:
    """
    Node in the truss.

    Parameters
    ----------
    name : str | None
        Node name.
    position : Position | None
        Node position in the x-y plane.

    Attributes
    ----------
    name : str
    position : Position
    graphic : RigidPivotPoint
        Graphics item for display.
    reactionY : float
        Vertical reaction at the node due to truss self-weight (positive up).
    """

    def __init__(self, name=None, position=None):
        self.name = name
        self.position = position if position is not None else Position()
        self.graphic = RigidPivotPoint(self.position.x, self.position.y, 10, 30)
        self.reactionY = 0.0

    def __eq__(self, other):
        """
        Overload == to compare nodes by name and position.
        """
        if self.name != other.name:
            return False
        if self.position != other.position:
            return False
        return True


class Link:
    """
    Structural link (truss member) connecting two nodes.

    Parameters
    ----------
    name : str
        Link name.
    node1 : str
        Name of node 1.
    node2 : str
        Name of node 2.
    length : float | None
        Link length (computed later).
    angleRad : float | None
        Link angle in radians (computed later).
    material : str | None
        Material name (e.g., 'steel', 'aluminum').
    width : float | None
        Cross-section width (e.g., in).
    thickness : float | None
        Cross-section thickness (e.g., in).

    Attributes
    ----------
    density : float
        Material density (lb/in^3) based on material.
    weight : float
        Link weight (lb) computed from density, area, and length.
    graphic : RigidLink
        Graphics item for display.
    """

    def __init__(self, name="", node1="1", node2="2",
                 length=None, angleRad=None,
                 material=None, width=None, thickness=None):
        self.name = name
        self.node1_Name = node1
        self.node2_Name = node2
        self.length = length
        self.angleRad = angleRad
        self.material = material
        self.width = width
        self.thickness = thickness
        self.density = 0.0
        self.weight = 0.0
        self.graphic = RigidLink(0, 0, 1, 1)
        self.graphic.name = name

    def __eq__(self, other):
        """
        Overload == to compare equivalence of two links.
        """
        if self.node1_Name != other.node1_Name:
            return False
        if self.node2_Name != other.node2_Name:
            return False
        if self.length != other.length:
            return False
        if self.angleRad != other.angleRad:
            return False
        if self.material != other.material:
            return False
        if self.width != other.width:
            return False
        if self.thickness != other.thickness:
            return False
        return True

    def set(self, node1=None, node2=None, length=None,
            angleRad=None, material=None, width=None, thickness=None):
        """
        Set link properties.

        Parameters
        ----------
        node1, node2 : str | None
            Node names.
        length : float | None
            Link length.
        angleRad : float | None
            Link angle in radians.
        material : str | None
            Material name.
        width, thickness : float | None
            Cross-section dimensions.
        """
        if node1 is not None:
            self.node1_Name = node1
        if node2 is not None:
            self.node2_Name = node2
        if length is not None:
            self.length = length
        if angleRad is not None:
            self.angleRad = angleRad
        if material is not None:
            self.material = material
        if width is not None:
            self.width = width
        if thickness is not None:
            self.thickness = thickness

    def compute_density(self):
        """
        Set the density based on the material name.

        Notes
        -----
        Uses approximate densities in lb/in^3:
        - steel: 0.283
        - aluminum: 0.101
        """
        if self.material is None:
            self.density = 0.0
        else:
            mat = self.material.lower().strip()
            if 'steel' in mat:
                self.density = 0.283
            elif 'al' in mat:
                self.density = 0.101
            else:
                self.density = 0.0

    def compute_weight(self):
        """
        Compute the link weight from density, cross-section, and length.

        Returns
        -------
        float
            Weight of the link (lb).
        """
        self.compute_density()
        if self.length is None or self.width is None or self.thickness is None:
            self.weight = 0.0
        else:
            area = self.width * self.thickness  # in^2
            self.weight = self.density * area * self.length  # lb
        return self.weight
#endregion


#region truss model
class TrussModel:
    """
    Data model for the truss: nodes, links, and material.

    Attributes
    ----------
    title : str | None
        Truss title.
    links : list[Link]
        List of links.
    nodes : list[Node]
        List of nodes.
    material : Material
        Global material properties.
    rct : Rectangle
        Bounding rectangle of the truss nodes.
    """

    def __init__(self):
        self.title = None
        self.links = []
        self.nodes = []
        self.material = Material()
        self.rct = Rectangle()

    def getNode(self, name):
        """
        Get a node by name.

        Parameters
        ----------
        name : str

        Returns
        -------
        Node | None
        """
        for n in self.nodes:
            if n.name == name:
                return n
        return None

    def getCenterPt(self):
        """
        Compute and store the rectangle that encloses all truss nodes.
        """
        if len(self.nodes) == 0:
            return
        rct = Rectangle()
        rct.left = self.nodes[0].position.x
        rct.right = self.nodes[0].position.x
        rct.top = self.nodes[0].position.y
        rct.bottom = self.nodes[0].position.y
        for n in self.nodes:
            if rct.left > n.position.x:
                rct.left = n.position.x
            if rct.right < n.position.x:
                rct.right = n.position.x
            if rct.top < n.position.y:
                rct.top = n.position.y
            if rct.bottom > n.position.y:
                rct.bottom = n.position.y
        self.rct = rct
#endregion


#region view
class TrussView:
    """
    View class responsible for drawing the truss and report.

    Attributes
    ----------
    scene : QGraphicsScene
        Graphics scene for drawing.
    te_Report : QTextEdit
        Widget for design report text.
    le_LongLinkName, le_LongLinkNode1, le_LongLinkNode2, le_LongLinkLength : QLineEdit
        Widgets for longest link info.
    gv : QGraphicsView
        Graphics view widget.
    """

    def __init__(self):
        # setup widgets for display. redefine these when you have a gui to work with
        self.scene = qtw.QGraphicsScene()
        self.le_LongLinkName = qtw.QLineEdit()
        self.le_LongLinkNode1 = qtw.QLineEdit()
        self.le_LongLinkNode2 = qtw.QLineEdit()
        self.le_LongLinkLength = qtw.QLineEdit()
        self.te_Report = qtw.QTextEdit()
        self.gv = qtw.QGraphicsView()

        # region setup pens and brushes and scene
        self.penLink = qtg.QPen(qtg.QColor("orange"))
        self.penLink.setWidth(1)

        self.penNode = qtg.QPen(qtc.Qt.darkBlue)
        self.penNode.setStyle(qtc.Qt.SolidLine)
        self.penNode.setWidth(1)

        self.penLabel = qtg.QPen(qtc.Qt.darkMagenta)
        self.penLabel.setStyle(qtc.Qt.SolidLine)
        self.penLabel.setWidth(1)

        self.penGridLines = qtg.QPen()
        self.penGridLines.setWidth(1)
        self.penGridLines.setColor(qtg.QColor.fromHsv(197, 144, 228, alpha=50))

        self.brushLink = qtg.QBrush(qtg.QColor.fromHsv(35, 255, 255, 64))
        self.brushPivot = qtg.QBrush(qtg.QColor.fromRgb(215, 215, 215, alpha=128))
        self.brushFill = qtg.QBrush(qtc.Qt.darkRed)
        self.brushNode = qtg.QBrush(qtg.QColor.fromCmyk(0, 0, 255, 0, alpha=100))
        self.brushGrid = qtg.QBrush(qtg.QColor.fromHsv(87, 98, 245, alpha=128))
        # endregion

    def setDisplayWidgets(self, args):
        """
        Connect the view to the GUI widgets.

        Parameters
        ----------
        args : tuple
            (te_Report, le_LongLinkName, le_LongLinkNode1,
             le_LongLinkNode2, le_LongLinkLength, gv)
        """
        self.te_Report = args[0]
        self.le_LongLinkName = args[1]
        self.le_LongLinkNode1 = args[2]
        self.le_LongLinkNode2 = args[3]
        self.le_LongLinkLength = args[4]
        self.gv = args[5]
        self.gv.setScene(self.scene)

    def displayReport(self, truss=None):
        """
        Build and display the design report text.

        Parameters
        ----------
        truss : TrussModel
        """
        st = '\tTruss Design Report\n'
        st += 'Title: {}\n'.format(truss.title)
        st += 'Static Factor of Safety: {:0.2f}\n'.format(truss.material.staticFactor)
        st += 'Ultimate Strength: {:0.2f}\n'.format(truss.material.uts)
        st += 'Yield Strength: {:0.2f}\n'.format(truss.material.ys)
        st += 'Modulus of Elasticity: {:0.2f}\n'.format(truss.material.E)
        st += '_____________Link Summary________________\n'
        st += 'Link\t(1)\t(2)\tLength\tAngle\n'
        longest = None
        for l in truss.links:
            if longest is None or l.length > longest.length:
                longest = l
            st += '{}\t{}\t{}\t{:0.2f}\t{:0.2f}\n'.format(
                l.name, l.node1_Name, l.node2_Name, l.length, l.angleRad
            )
        self.te_Report.setText(st)
        if longest is not None:
            self.le_LongLinkName.setText(longest.name)
            self.le_LongLinkLength.setText("{:0.2f}".format(longest.length))
            self.le_LongLinkNode1.setText(longest.node1_Name)
            self.le_LongLinkNode2.setText(longest.node2_Name)

    def buildScene(self, truss=None):
        """
        Build the graphics scene: grid, links, and nodes.

        Parameters
        ----------
        truss : TrussModel
        """
        truss.getCenterPt()
        rct = truss.rct
        rct.left -= 50
        rct.right += 50
        rct.top += 50
        rct.bottom -= 50

        self.scene.clear()
        self.drawAGrid(DeltaX=10, DeltaY=10,
                       Height=abs(rct.height()),
                       Width=abs(rct.width()),
                       CenterX=0, CenterY=0)
        self.drawLinks(truss=truss)
        self.drawNodes(truss=truss)

    def drawAGrid(self, DeltaX=10, DeltaY=10,
                  Height=320, Width=180,
                  CenterX=120, CenterY=60):
        """
        Draw a rectangular grid in the scene.

        Parameters
        ----------
        DeltaX, DeltaY : float
            Grid spacing in x and y.
        Height, Width : float
            Grid dimensions.
        CenterX, CenterY : float
            Grid center in scene coordinates.
        """
        Pen = self.penGridLines
        Brush = self.brushGrid

        height = self.scene.sceneRect().height() if Height is None else Height
        width = self.scene.sceneRect().width() if Width is None else Width
        left = self.scene.sceneRect().left() if CenterX is None else (CenterX - width / 2.0)
        right = self.scene.sceneRect().right() if CenterX is None else (CenterX + width / 2.0)
        top = -1.0 * self.scene.sceneRect().top() if CenterY is None else (CenterY - height / 2.0)
        bottom = -1.0 * self.scene.sceneRect().bottom() if CenterY is None else (CenterY + height / 2.0)

        pen = qtg.QPen() if Pen is None else Pen

        if Brush is not None:
            rect = qtw.QGraphicsRectItem(left, top, width, height)
            rect.setBrush(Brush)
            rect.setPen(pen)
            self.scene.addItem(rect)

        x = left
        while x <= right:
            lVert = qtw.QGraphicsLineItem(x, top, x, bottom)
            lVert.setPen(pen)
            self.scene.addItem(lVert)
            x += DeltaX

        y = bottom
        while y >= top:
            lHor = qtw.QGraphicsLineItem(left, y, right, y)
            lHor.setPen(pen)
            self.scene.addItem(lHor)
            y -= DeltaY

    def drawLinks(self, truss=None):
        """
        Draw all links in the truss.

        Parameters
        ----------
        truss : TrussModel
        """
        truss.getCenterPt()
        rct = truss.rct
        offset = Position(x=rct.centerX(), y=rct.centerY())

        for l in truss.links:
            n1 = truss.getNode(l.node1_Name)
            n2 = truss.getNode(l.node2_Name)
            l.graphic = RigidLink(
                n1.position.x - offset.x,
                -(n1.position.y - offset.y),
                n2.position.x - offset.x,
                -(n2.position.y - offset.y),
                radius=3,
                pen=self.penLink,
                brush=self.brushLink,
                name="link name = " + l.name
            )
            # build tooltip string with weight and material info
            st = 'link: {}\n'.format(l.name)
            st += 'start = ({:0.3f}, {:0.3f})\n'.format(
                n1.position.x, n1.position.y)
            st += 'end = ({:0.3f}, {:0.3f})\n'.format(
                n2.position.x, n2.position.y)
            st += 'length = {:0.3f}\n'.format(l.length)
            st += 'angle = {:0.3f} rad\n'.format(l.angleRad)
            st += 'material = {}\n'.format(l.material)
            st += 'width = {:0.3f}, thickness = {:0.3f}\n'.format(
                l.width if l.width is not None else 0.0,
                l.thickness if l.thickness is not None else 0.0
            )
            st += 'weight = {:0.3f} lb'.format(l.weight)
            l.graphic.setToolTip(st)
            self.scene.addItem(l.graphic)

    def drawNodes(self, truss=None, scene=None):
        """
        Draw all nodes in the truss, including supports and tooltips.

        Parameters
        ----------
        truss : TrussModel
        scene : QGraphicsScene | None
            Unused; kept for compatibility.
        """
        truss.getCenterPt()
        rct = truss.rct
        offset = Position(x=rct.centerX(), y=rct.centerY())

        for n in truss.nodes:
            x = n.position.x - offset.x
            y = (n.position.y - offset.y)

            # support graphics: left and right as pinned/roller
            if n.name.lower() == 'left':
                n.graphic = RigidPivotPoint(x, -y, 10, 18,
                                            brush=self.brushPivot,
                                            name=n.name)
                self.scene.addItem(n.graphic)
            elif n.name.lower() == 'right':
                # "roller" support: reuse RigidPivotPoint but different width
                n.graphic = RigidPivotPoint(x, -y, 10, 18,
                                            brush=self.brushPivot,
                                            name=n.name + " (roller)")
                self.scene.addItem(n.graphic)

            toolTip = "Node: {}".format(n.name)
            toolTip += "\nposition = ({:0.3f}, {:0.3f})".format(
                n.position.x, n.position.y)
            # add vertical reaction if present
            if abs(n.reactionY) > 1e-6:
                toolTip += "\nVertical reaction = {:0.3f} lb".format(n.reactionY)

            self.drawACircle(centerX=x,
                             centerY=y,
                             Radius=8,
                             pen=self.penNode,
                             brush=self.brushNode,
                             name=toolTip,
                             tooltip=toolTip)
            self.drawALabel(x=x - 5, y=y + 15,
                            str=n.name,
                            pen=self.penLabel)

    def drawALabel(self, x, y, str='', pen=None, brush=None, tip=None):
        """
        Draw a text label at (x, y).

        Parameters
        ----------
        x, y : float
            Label position in scene coordinates.
        str : str
            Text to display.
        pen : QPen | None
            Pen for text color.
        brush : QBrush | None
            Optional background brush.
        tip : str | None
            Tooltip text.
        """
        lbl = qtw.QGraphicsTextItem(str)
        w = lbl.boundingRect().width()
        h = lbl.boundingRect().height()
        lbl.setX(x - w / 2.0)
        lbl.setY(-y - h / 2.0)
        if tip is not None:
            lbl.setToolTip(tip)
        if pen is not None:
            lbl.setDefaultTextColor(pen.color())
        if brush is not None:
            bkg = qtw.QGraphicsRectItem(lbl.x(), lbl.y(), w, h)
            bkg.setBrush(brush)
            outlinePen = qtg.QPen(brush.color())
            bkg.setPen(outlinePen)
            self.scene.addItem(bkg)
        self.scene.addItem(lbl)

    def drawACircle(self, centerX, centerY, Radius,
                    angle=0, brush=None, pen=None,
                    name=None, tooltip=None):
        """
        Draw a circle (ellipse) at the given center.

        Parameters
        ----------
        centerX, centerY : float
            Center coordinates in scene coordinates.
        Radius : float
            Circle radius.
        angle : float
            Unused; kept for compatibility.
        brush, pen : QBrush, QPen | None
            Drawing styles.
        name : str | None
            Optional data tag.
        tooltip : str | None
            Tooltip text.
        """
        ellipse = qtw.QGraphicsEllipseItem(
            centerX - Radius,
            -1.0 * (centerY + Radius),
            2 * Radius,
            2 * Radius
        )
        if pen is not None:
            ellipse.setPen(pen)
        if brush is not None:
            ellipse.setBrush(brush)
        if name is not None:
            ellipse.setData(0, name)
        if tooltip is not None:
            ellipse.setToolTip(tooltip)
        self.scene.addItem(ellipse)
#endregion


#region controller
class TrussController:
    """
    Controller for the truss application.

    Responsibilities
    ----------------
    - Parse input file and build TrussModel.
    - Compute link geometry, weights, and support reactions.
    - Instruct the view to display the report and graphics.
    - Provide controller-level accessors so the App never calls view directly.
    """

    def __init__(self):
        self.truss = TrussModel()
        self.view = TrussView()

    # region MVC helper methods
    def setDisplayWidgets(self, args):
        """
        Connect the controller's view to the GUI widgets.

        Parameters
        ----------
        args : tuple
            (te_Report, le_LongLinkName, le_LongLinkNode1,
             le_LongLinkNode2, le_LongLinkLength, gv)
        """
        self.view.setDisplayWidgets(args)

    def getScene(self):
        """
        Returns
        -------
        QGraphicsScene
            The graphics scene used by the view.
        """
        return self.view.scene

    def installEventFilter(self, obj):
        """
        Install an event filter on the view's scene.

        Parameters
        ----------
        obj : QObject
            Object that will receive events.
        """
        self.view.scene.installEventFilter(obj)

    def sceneItemAt(self, pos, transform):
        """
        Get the graphics item at a given scene position.

        Parameters
        ----------
        pos : QPointF
            Scene position.
        transform : QTransform
            View transform.

        Returns
        -------
        QGraphicsItem | None
        """
        return self.view.scene.itemAt(pos, transform)

    def sceneItemsAt(self, pos):
        """
        Get all graphics items at a given scene position.

        Parameters
        ----------
        pos : QPointF

        Returns
        -------
        list[QGraphicsItem]
        """
        return self.view.scene.items(pos)
    # endregion

    # region model building and analysis
    def ImportFromFile(self, data):
        """
        Import truss data from a list of strings (file lines).

        Parameters
        ----------
        data : list[str]
            Lines from the input file.
        """
        self.truss = TrussModel()
        for L in data:
            L = L.strip()
            if L.find('#') == 0 or len(L) == 0:
                continue
            Cells = L.split(',')
            if len(Cells) <= 1:
                continue
            key = Cells[0].lower().strip()
            if key.find('material') >= 0:
                sut = float(Cells[1].strip())
                sy = float(Cells[2].strip())
                E = float(Cells[3].strip())
                self.truss.material = Material(uts=sut, ys=sy, modulus=E)
            elif key.find('static') >= 0:
                sf = float(Cells[1].strip())
                self.truss.material.staticFactor = sf
            elif key.find('title') >= 0:
                # optional title line
                self.truss.title = Cells[1].strip().strip("'").strip('"')
            elif key.find('node') >= 0:
                name = Cells[1].strip()
                x = float(Cells[2].strip())
                y = float(Cells[3].strip())
                self.truss.nodes.append(
                    Node(name=name, position=Position(x=x, y=y))
                )
            elif key.find('link') >= 0:
                # Expected format now:
                # link, name, node1, node2, material, width, thickness
                name = Cells[1].strip()
                n1 = Cells[2].strip()
                n2 = Cells[3].strip()
                material = Cells[4].strip() if len(Cells) > 4 else 'steel'
                width = float(Cells[5].strip()) if len(Cells) > 5 else 1.0
                thickness = float(Cells[6].strip()) if len(Cells) > 6 else 1.0
                self.truss.links.append(
                    Link(name=name,
                         node1=n1,
                         node2=n2,
                         material=material,
                         width=width,
                         thickness=thickness)
                )

        self.calcLinkVals()
        self.computeLinkWeights()
        self.computeSupportReactions()
        self.displayReport()
        self.drawTruss()

    def hasNode(self, name):
        """
        Check if a node with the given name exists.

        Parameters
        ----------
        name : str

        Returns
        -------
        bool
        """
        for n in self.truss.nodes:
            if n.name == name:
                return True
        return False

    def addNode(self, node):
        """
        Add a node to the truss.

        Parameters
        ----------
        node : Node
        """
        self.truss.nodes.append(node)

    def getNode(self, name):
        """
        Get a node by name.

        Parameters
        ----------
        name : str

        Returns
        -------
        Node | None
        """
        return self.truss.getNode(name)

    def addLink(self, link):
        """
        Add a link to the truss.

        Parameters
        ----------
        link : Link
        """
        self.truss.links.append(link)

    def calcLinkVals(self):
        """
        Compute link lengths and angles from node positions.
        """
        for l in self.truss.links:
            n1 = self.getNode(l.node1_Name) if self.hasNode(l.node1_Name) else None
            n2 = self.getNode(l.node2_Name) if self.hasNode(l.node2_Name) else None
            if n1 is not None and n2 is not None:
                r = n2.position - n1.position
                l.length = r.mag()
                l.angleRad = r.getAngleRad()

    def computeLinkWeights(self):
        """
        Compute weights for all links.
        """
        for l in self.truss.links:
            l.compute_weight()

    def computeSupportReactions(self):
        """
        Compute vertical reactions at the left and right supports
        due to the self-weight of the truss.

        Notes
        -----
        Assumes:
        - 'Left' and 'Right' nodes exist.
        - Reactions are computed from static equilibrium:
          sum Fy = 0, sum M_left = 0.
        - Each link weight is applied at its midspan.
        """
        left = self.getNode('Left')
        right = self.getNode('Right')
        if left is None or right is None:
            return

        L = right.position.x - left.position.x
        if abs(L) < 1e-6:
            return

        W_total = 0.0
        M_left = 0.0
        for l in self.truss.links:
            n1 = self.getNode(l.node1_Name)
            n2 = self.getNode(l.node2_Name)
            if n1 is None or n2 is None:
                continue
            x_mid = 0.5 * (n1.position.x + n2.position.x)
            W = l.weight
            W_total += W
            M_left += W * (x_mid - left.position.x)

        R_right = M_left / L
        R_left = W_total - R_right

        left.reactionY = R_left
        right.reactionY = R_right
    # endregion

    # region view calls
    def displayReport(self):
        """
        Ask the view to display the design report.
        """
        self.view.displayReport(truss=self.truss)

    def drawTruss(self):
        """
        Ask the view to build the graphics scene.
        """
        self.view.buildScene(truss=self.truss)
    # endregion
#endregion
