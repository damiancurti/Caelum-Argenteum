/*
** State stepping / sprite drawing adapted from GZDoom playerdisplay.zs
** The player display for the player setup and class selection screen
**
**---------------------------------------------------------------------------
** Copyright 2010-2017 Christoph Oelckers
** All rights reserved.
**
** Redistribution and use in source and binary forms, with or without
** modification, are permitted provided that the following conditions
** are met:
**
** 1. Redistributions of source code must retain the above copyright
**    notice, this list of conditions and the following disclaimer.
** 2. Redistributions in binary form must reproduce the above copyright
**    notice, this list of conditions and the following disclaimer in the
**    documentation and/or other materials provided with the distribution.
** 3. The name of the author may not be used to endorse or promote products
**    derived from this software without specific prior written permission.
**
** THIS SOFTWARE IS PROVIDED BY THE AUTHOR ``AS IS'' AND ANY EXPRESS OR
** IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES
** OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED.
** IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT,
** INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT
** NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
** DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
** THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
** (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF
** THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
**---------------------------------------------------------------------------
**
*/

// #148: el visor usa la misma API que ListMenuItemPlayerDisplay de GZDoom.
// Sólo recorre estados y dibuja texturas: no crea actores ni ejecuta acciones.
class CaelumCharacterPreview : Object ui
{
    State Frame;
    int FrameTics;
    int Rotation;
    bool Walking;
    bool Gloved;
    int Race, Sex, SkinTone, BeastForm;
    int Face, HairStyle, HairColor, FaceDetail;
    double ActorHeight;

    void Reset()
    {
        let body=GetDefaultByType("CaelumPlayer");
        Frame=Walking ? body.SeeState : body.SpawnState;
        FrameTics=Frame==null ? 0 : Frame.Tics;
    }

    void Tick()
    {
        if(Frame==null)Reset();
        if(Frame!=null && Frame.Tics!=-1 && Frame.NextState!=null && --FrameTics<=0)
        {
            Frame=Frame.NextState;
            FrameTics=Frame.Tics;
        }
    }

    void Turn(int direction) { Rotation=(Rotation+direction+8)%8; }
    void ToggleWalking() { Walking=!Walking;Reset(); }

    void Layer(String folder,String piece,double x,double y,double extent)
    {
        let texture=TexMan.CheckForTexture(folder..piece..String.Format("_%d.png",Rotation));
        if(!texture.IsValid())return;
        double pixels=Screen.GetHeight()/600.0;
        Screen.DrawTexture(texture,false,(x-extent/2)*pixels,(y-extent/2)*pixels,
            DTA_DestWidthF,extent*pixels,DTA_DestHeightF,extent*pixels);
    }

    void Draw(double left,double width,double floorY,double zoom)
    {
        if(Frame==null)Reset();
        if(Frame==null)return;
        int id=CaelumAppearance.Identity(Race,Sex,BeastForm);
        int pose=CaelumAppearance.PoseFor(Frame.sprite,Frame.Frame);
        int group; Vector3 center;
        [group,center]=CaelumPaintedPlayer.HeadPose(id,pose);
        double height=ActorHeight>0?ActorHeight:GetDefaultByType("CaelumPlayer").Height;
        double unit=Min(zoom*height,296.0)/CaelumAppearanceRegistry.StandingHeight(id,Gloved);
        double x=left+width*0.23;
        String folder=String.Format("graphics/caelum/creator/%d/",id);
        // Las vistas de cuerpo tienen dos píxeles por unidad y el suelo en la fila 368.
        Layer(folder,String.Format("b%d_%d",pose,Gloved?3:SkinTone),x,floorY-88*unit,192*unit);
        // El punto de unión usa la misma proyección que la malla en cada paso y giro.
        double angle=-45.0*Rotation;
        double hx=x+(Sin(angle)*center.X-Cos(angle)*center.Y)*unit;
        double hy=floorY-center.Z*unit;
        String facePart=String.Format("f%d_%d",Face,SkinTone);
        String hairPart=String.Format("h%d_%d",HairStyle,id>=6?SkinTone:HairColor);
        String detailPart=String.Format("d%d_%d",Face,FaceDetail);
        bool hasHair=id<6 || HairStyle>0;
        Layer(folder,facePart,hx,hy,64*unit);
        if(FaceDetail>0)Layer(folder,detailPart,hx,hy,64*unit);
        if(hasHair)Layer(folder,hairPart,hx,hy,64*unit);
        // Retrato de detalle con las mismas capas y orientación que la figura.
        double side=Min(300.0,width*0.55);
        double cx=left+width*0.705;
        Layer(folder,"shoulders",cx,278,side);
        Layer(folder,facePart,cx,278,side);
        if(FaceDetail>0)Layer(folder,detailPart,cx,278,side);
        if(hasHair)Layer(folder,hairPart,cx,278,side);
    }
}
