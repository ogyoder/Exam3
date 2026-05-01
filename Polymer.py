#region imports
import math
import random as rnd
from datetime import datetime
from copy import deepcopy as dc
#endregion


#region class definitions
class Position:
    """
    by Jim Smay, last edit: 04/27/2022

    A simple 3D position/vector class for holding a point in space and
    performing basic vector arithmetic and geometry.
    """

    def __init__(self, pos=None, x=None, y=None, z=None):
        """
        Initialize a Position object.

        :param pos: Optional tuple (x, y, z) to set coordinates.
        :param x: Optional x-coordinate as float.
        :param y: Optional y-coordinate as float.
        :param z: Optional z-coordinate as float.
        """
        # set default values
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

        # unpack position from a tuple if given
        if pos is not None:
            self.x, self.y, self.z = pos

        # override the x,y,z defaults if they are given as arguments
        self.x = x if x is not None else self.x
        self.y = y if y is not None else self.y
        self.z = z if z is not None else self.z

    # region operator overloads
    def __add__(self, other):
        """Vector addition of two Position objects."""
        return Position((self.x + other.x, self.y + other.y, self.z + other.z))

    def __iadd__(self, other):
        """In-place vector addition or scalar addition."""
        if type(other) in (float, int):
            self.x += other
            self.y += other
            self.z += other
            return self
        if type(other) == Position:
            self.x += other.x
            self.y += other.y
            self.z += other.z
            return self
        return self

    def __sub__(self, other):
        """Vector subtraction of two Position objects."""
        return Position((self.x - other.x, self.y - other.y, self.z - other.z))

    def __isub__(self, other):
        """In-place vector subtraction or scalar subtraction."""
        if type(other) in (float, int):
            self.x -= other
            self.y -= other
            self.z -= other
            return self
        if type(other) == Position:
            self.x -= other.x
            self.y -= other.y
            self.z -= other.z
            return self
        return self

    def __mul__(self, other):
        """
        Overload * for scalar multiplication or elementwise product.

        :param other: float/int for scalar multiply or Position for elementwise.
        """
        if type(other) in (float, int):
            return Position((self.x * other, self.y * other, self.z * other))
        if type(other) is Position:
            return Position((self.x * other.x, self.y * other.y, self.z * other.z))
        return self

    def __rmul__(self, other):
        """Right-hand scalar multiplication."""
        return self * other

    def __imul__(self, other):
        """In-place scalar multiplication."""
        if type(other) in (float, int):
            self.x *= other
            self.y *= other
            self.z *= other
            return self
        return self

    def __truediv__(self, other):
        """Scalar division returning a new Position."""
        if type(other) in (float, int):
            return Position((self.x / other, self.y / other, self.z / other))
        return self

    def __idiv__(self, other):
        """In-place scalar division (Python 2 style, kept for compatibility)."""
        if type(other) in (float, int):
            self.x /= other
            self.y /= other
            self.z /= other
            return self
        return self

    def __round__(self, n=None):
        """Return a rounded copy of this Position."""
        if n is not None:
            return Position(x=round(self.x, n), y=round(self.y, n), z=round(self.z, n))
        return self
    # endregion

    def set(self, strXYZ=None, tupXYZ=None, SI=True):
        """
        Set position by string '(x,y,z)' or tuple (x, y, z).

        :param strXYZ: String representation '(x,y,z)'.
        :param tupXYZ: Tuple (x, y, z).
        :param SI: If False, multiplies by 3.3 (legacy scaling).
        """
        lenCF = 1 if SI else 3.3
        if strXYZ is not None:
            cells = strXYZ.replace('(', '').replace(')', '').strip().split(',')
            x, y, z = float(cells[0]), float(cells[1]), float(cells[2])
            self.x = lenCF * float(x)
            self.y = lenCF * float(y)
            self.z = lenCF * float(z)
        elif tupXYZ is not None:
            x, y, z = tupXYZ
            self.x = lenCF * float(x)
            self.y = lenCF * float(y)
            self.z = lenCF * float(z)

    def getTup(self):
        """
        Return the position as a tuple.

        :return: (x, y, z)
        """
        return (self.x, self.y, self.z)

    def getStr(self, nPlaces=3, SI=True, scientific=False):
        """
        Get a string representation of the position.

        :param nPlaces: Number of decimal places in formatted string.
        :param SI: If False, multiplies by 3.3 (legacy scaling).
        :param scientific: Use scientific notation if True.
        :return: A formatted, comma-delimited string.
        """
        lenCF = 1 if SI else 3.3
        fmtStr = '{:.' + str(nPlaces) + ('e}' if scientific else 'f}')
        return (
            fmtStr.format(self.x * lenCF)
            + ', '
            + fmtStr.format(self.y * lenCF)
            + ', '
            + fmtStr.format(self.z * lenCF)
        )

    def mag(self):
        """
        Compute the magnitude (length) of the vector.

        :return: Magnitude as float.
        """
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def normalize(self):
        """
        Normalize this vector in-place to unit length.
        """
        l = self.mag()
        if l <= 0.0:
            return
        self.__idiv__(l)

    def normalize2D(self):
        """
        Normalize this vector in the x-y plane (z set to 0).
        """
        self.z = 0.0
        self.normalize()

    def getAngleRad_XYPlane(self):
        """
        Get angle of position relative to origin in x-y plane.

        :return: Angle in radians.
        """
        l = self.mag()
        if l <= 0.0:
            return 0
        if self.y >= 0.0:
            return math.acos(self.x / l)
        return 2.0 * math.pi - math.acos(self.x / l)

    def getAngleDeg_XYPlane(self):
        """
        Get angle of position relative to origin in x-y plane.

        :return: Angle in degrees.
        """
        return 180.0 / math.pi * self.getAngleRad_XYPlane()

    def midPt(self, p2=None):
        """
        Find midpoint between self and p2.

        :param p2: A Position object.
        :return: Position at the midpoint.
        """
        return Position(
            x=self.x + 0.5 * (p2.x - self.x),
            y=self.y + 0.5 * (p2.y - self.y),
            z=self.z + 0.5 * (p2.z - self.z),
        )

    def distTo(self, p2=None):
        """
        Calculate the distance to another position p2.

        :param p2: Another Position or None (distance to origin).
        :return: Distance as float.
        """
        if p2 is None:
            return self.mag()
        return (self - p2).mag()

    def getRndDir(self):
        """
        Calculate a unit vector in a random direction.

        :return: A Position representing a random unit vector.
        """
        rnd.seed(datetime.now().second)
        d = Position(x=rnd.random(), y=rnd.random(), z=rnd.random())
        d -= 0.5
        d.normalize()
        return d

    def getRndPosOnSphere(self, radius=1.0):
        """
        Calculate a random position on a sphere of given radius around self.

        :param radius: Sphere radius as float.
        :return: A Position radius away from self.
        """
        rndVec = radius * self.getRndDir()
        return self + rndVec


class molecule:
    """
    Simple molecule class representing a single mer or particle.
    """

    def __init__(self, molecularWeight=12, position=Position()):
        """
        Initialize a molecule.

        :param molecularWeight: Molecular weight in Daltons (g/mol).
        :param position: Position object for location in 3D space.
        """
        self.MW = molecularWeight
        self.position = position


class macroMolecule:
    """
    Class representing a polymer macromolecule as a freely jointed chain.
    """

    def __init__(self, degreeOfPolymerization=1000, segmentLength=0.154E-9, merWt=14):
        """
        Initialize a macromolecule.

        :param degreeOfPolymerization: Number of mers (links) in the chain.
        :param segmentLength: Average bond length between mers (m).
        :param merWt: Molecular weight of a single mer (g/mol).
        """
        self.merWt = merWt
        self.N = int(degreeOfPolymerization)  # degree of polymerization
        self.MW = self.N * merWt
        self.segmentLength = segmentLength
        self.centerOfMass = Position()
        self.radiusOfGyration = 0.0
        self.radiusOfInfluence = 0.0
        self.endToEndDistance = 0.0
        self.mers = []  # list of mer molecules

    @classmethod
    def from_normal_distribution(cls, targetN, std_fraction=0.1, segmentLength=0.154E-9, merWt=14):
        """
        Create a macromolecule whose degree of polymerization is drawn from
        a normal distribution with mean = targetN and std = std_fraction * targetN.

        :param targetN: Target degree of polymerization (mean of distribution).
        :param std_fraction: Fraction of targetN used as standard deviation.
        :param segmentLength: Segment length in meters.
        :param merWt: Mer molecular weight in g/mol.
        :return: macroMolecule instance with randomized N.
        """
        mu = float(targetN)
        sigma = std_fraction * mu
        # draw N from normal distribution and ensure at least 1
        N_draw = max(1, int(round(rnd.gauss(mu, sigma))))
        return cls(degreeOfPolymerization=N_draw, segmentLength=segmentLength, merWt=merWt)

    def freelyJointedChainModel(self):
        """
        Execute the freely jointed chain model to build the polymer chain.

        Steps:
        1. Pin the initial mer at (0, 0, 0).
        2. Use Position.getRndDir() to get a random direction.
        3. Place the next mer at a distance of segmentLength from the current mer.
        4. Repeat steps 2–3 for remaining links.
        5. Calculate center of mass, radius of gyration, and end-to-end distance.
        """
        # Step 1: initial mer at origin
        lastPosition = Position(x=0.0, y=0.0, z=0.0)
        self.mers = []

        # Steps 2, 3, 4: build chain
        M = int(self.N)
        for n in range(M):
            m = molecule(molecularWeight=self.merWt)
            # first and last mer have one extra hydrogen
            m.MW += 1 if (n == 0 or n == (self.N - 1)) else 0
            m.position = lastPosition.getRndPosOnSphere(self.segmentLength)
            self.mers.append(m)
            lastPosition = m.position


        # Step 5: compute center of mass
        total = Position()
        for m in self.mers:
            total += m.MW * m.position
        self.centerOfMass = total / self.MW

        # end-to-end distance
        self.endToEndDistance = (self.mers[0].position - self.mers[-1].position).mag()

        # radius of gyration
        total_rg = 0.0
        for mer in self.mers:
            dist_sq = mer.position.distTo(self.centerOfMass) ** 2
            total_rg += mer.MW * dist_sq

        self.radiusOfGyration = (total_rg / (self.merWt * self.N + 2)) ** 0.5


        # end-to-end distance
        self.endToEndDistance = (self.mers[0].position - self.mers[-1].position).mag()

        # radius of gyration
        self.radiusOfGyration = (
            sum(
                [
                    mer.MW * (mer.position.distTo(self.centerOfMass) ** 2)
                    for mer in self.mers
                ]
            )
            / (self.merWt * self.N + 2)
        ) ** 0.5
#endregion
