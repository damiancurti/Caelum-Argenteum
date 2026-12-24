// #1135. Estimaciones editables en SI para agua quieta y cuerpos sin traje estanco.
class CaelumHydroData : Object
{
    const FRESH_KG_M3 = 1000.0;
    const SEA_KG_M3 = 1025.0;
    const TISSUE_KG_M3 = 1050.0;
    const RESIDUAL_M3_KG = 0.000015;
    const FULL_M3_KG = 0.000075;
    const DRAG_COEFFICIENT = 1.0;
    // Al nadar, la mayor parte del volumen queda bajo el nivel de los ojos.
    const ABOVE_EYES = 0.02;
}
