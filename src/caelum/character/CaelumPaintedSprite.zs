// Restaurar el sprite de juego antes de actualizar estados y armas.
mixin class CaelumPaintedSprite
{
    transient int PaintedSource, PaintedTarget;
    transient bool AppliedPaintedSprite;

    void RestorePaintedSprite(int family)
    {
        if(!AppliedPaintedSprite)sprite=CaelumPaintedFigure.OriginalFor(family,sprite);
        else if(sprite==PaintedTarget)sprite=PaintedSource;
    }
    void ApplyPaintedSprite(int family)
    {
        if(!AppliedPaintedSprite || PaintedSource!=sprite)
        {
            PaintedSource=sprite;
            PaintedTarget=CaelumPaintedFigure.SpriteFor(family,sprite);
            AppliedPaintedSprite=true;
        }
        sprite=PaintedTarget;
    }
}
