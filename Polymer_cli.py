#region imports
import statistics as stats
from Polymer import macroMolecule, Position
#endregion


#region helper functions
def prompt_with_default(prompt_text, default_value):
    """
    Prompt the user for input with a default value.

    :param prompt_text: Text to display to the user (without default).
    :param default_value: Value used if user presses Enter.
    :return: Parsed float from user input or default_value.
    """
    raw = input(f"{prompt_text} ({default_value})?: ").strip()
    if raw == "":
        return float(default_value)
    return float(raw)


def compute_pdi(mw_list):
    """
    Compute the polydispersity index (PDI) from a list of molecular weights.

    :param mw_list: List of molecular weights (g/mol).
    :return: PDI = Mw / Mn.
    """
    if len(mw_list) == 0:
        return 0.0
    mn = sum(mw_list) / len(mw_list)  # number-average MW
    mw = sum(m ** 2 for m in mw_list) / sum(mw_list)  # weight-average MW
    return mw / mn if mn > 0 else 0.0


def average_center_of_mass(cm_list):
    """
    Compute the average center of mass from a list of Position objects.

    :param cm_list: List of Position objects (centers of mass).
    :return: Position representing the average center of mass.
    """
    if len(cm_list) == 0:
        return Position()
    x_avg = sum(p.x for p in cm_list) / len(cm_list)
    y_avg = sum(p.y for p in cm_list) / len(cm_list)
    z_avg = sum(p.z for p in cm_list) / len(cm_list)
    return Position(x=x_avg, y=y_avg, z=z_avg)
#endregion


#region main
def main():
    """
    Main entry point for the polymer simulation CLI.

    Steps:
    1. Ask user for target degree of polymerization (N) and number of molecules.
    2. For each molecule, draw N from N(targetN, 0.1*targetN) and build a
       freely jointed chain.
    3. Collect center of mass, end-to-end distance, radius of gyration, and MW.
    4. Compute averages, standard deviations, and PDI.
    5. Print results in the requested format.
    """
    # --- Step 1: user input ---
    target_N = prompt_with_default("degree of polymerization", 1000)
    n_molecules = int(prompt_with_default("How many molecules", 50))

    centers = []
    end_to_end_list = []
    rg_list = []
    mw_list = []

    # --- Step 2 & 3: simulate molecules ---
    for _ in range(n_molecules):
        # Create macromolecule with N drawn from normal distribution
        macro = macroMolecule.from_normal_distribution(targetN=target_N, std_fraction=0.1)
        macro.freelyJointedChainModel()

        centers.append(macro.centerOfMass)
        end_to_end_list.append(macro.endToEndDistance)
        rg_list.append(macro.radiusOfGyration)
        mw_list.append(macro.MW)

    # --- Step 4: statistics ---
    avg_cm = average_center_of_mass(centers)

    # convert distances from meters to micrometers (μm) and nm where needed
    end_to_end_um = [d * 1e6 for d in end_to_end_list]
    rg_um = [r * 1e6 for r in rg_list]

    avg_e2e = stats.mean(end_to_end_um) if len(end_to_end_um) > 0 else 0.0
    std_e2e = stats.stdev(end_to_end_um) if len(end_to_end_um) > 1 else 0.0

    avg_rg = stats.mean(rg_um) if len(rg_um) > 0 else 0.0
    std_rg = stats.stdev(rg_um) if len(rg_um) > 1 else 0.0

    pdi = compute_pdi(mw_list)

    # center of mass in nm
    cm_x_nm = avg_cm.x * 1e9
    cm_y_nm = avg_cm.y * 1e9
    cm_z_nm = avg_cm.z * 1e9

    # --- Step 5: output ---
    print(
        f"\nMetrics for {n_molecules} molecules of degree of polymerization = {int(target_N)}"
    )
    print(
        f"Avg. Center of Mass (nm) = "
        f"{cm_x_nm:0.3f}, {cm_y_nm:0.3f}, {cm_z_nm:0.3f}"
    )

    print("End-to-end distance (μm):")
    print(f"\tAverage = {avg_e2e:0.3f}")
    print(f"\tStd. Dev. = {std_e2e:0.3f}")

    print("Radius of gyration (μm):")
    print(f"\tAverage = {avg_rg:0.3f}")
    print(f"\tStd. Dev. = {std_rg:0.3f}")

    print(f"PDI = {pdi:0.2f}")


if __name__ == "__main__":
    main()
#endregion
