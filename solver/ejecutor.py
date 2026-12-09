import time
import pulp

# Ejecuta el modelo con el solver CBC y reporta cómo fue la ejecución

def resolver(mc, limite_seg: int = 60):
    t0 = time.perf_counter()  # Mide el tiempo antes y después de resolver
    mc.prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=limite_seg)) # Llama al solver

    return {
        "estado": pulp.LpStatus[mc.prob.status],
        "tiempo": time.perf_counter() - t0,
        "n_variables": len(mc.prob.variables()),
        "n_restricciones": len(mc.prob.constraints),
        "objetivo": pulp.value(mc.prob.objective),
    } # Se devuelve un diccionario con el estado de la solución