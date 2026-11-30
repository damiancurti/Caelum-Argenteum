// Cámara de control situada en la calle, con la altura y la vista del personaje.
class CA956StreetView : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=="door981_saved" || e.Name=="door981_crossed")
        {
            let saved=CaelumPlayer(players[e.Player].mo);
            if(!saved)return;
            vector2 delta=saved.Pos.XY-(e.Args[0],e.Args[1]);
            if(e.Name=="door981_saved")
            {
                if(delta.Length()>3 || !saved.TestMobjLocation()) {Console.Printf("CA956 FAIL saved player at %.2f %.2f",saved.Pos.X,saved.Pos.Y);return;}
                saved.CharacterCreationComplete=true;saved.CreationWizardOpen=false;
                Console.Printf("CA981 SAVED POSITION %.2f %.2f",saved.Pos.X,saved.Pos.Y);
            }
            else
            {
                double along=delta.X*Cos(e.Args[2])+delta.Y*Sin(e.Args[2]);
                if(along<23 || !saved.TestMobjLocation()) {Console.Printf("CA956 FAIL historical door crossing %.2f",along);return;}
                Console.Printf("CA981 CROSSED %.2f",along);
            }
            return;
        }
        if(e.Name!="door956_view" && e.Name!="door956_point" && e.Name!="door956_aim" && e.Name!="door956_arrival")return;
        let user=CaelumPlayer(players[e.Player].mo);
        if(user==null)return;
        if(e.Name=="door956_arrival")
        {
            bool atlas=e.Args[2]!=0, inside=e.Args[1]!=0;
            int sheet=e.Args[2];
            String exterior=sheet==0 ? "MAP03" : sheet==3 ? "CABARRAS" : sheet==4 ? "CABAPLAN" : sheet==84 ? "CABAIRES" : String.Format("CAAT%02d",sheet);
            String expected=inside ? (atlas ? String.Format("UH%02d%03d",sheet,e.Args[0]) : String.Format("CAH%03d",e.Args[0])) : exterior;
            if(level.MapName!=expected){Console.Printf("CA956 FAIL arrival at %s expected %s",level.MapName,expected);return;}
            Console.Printf("CA956 ARRIVAL %s %d %d %.3f %.3f",level.MapName,e.Args[0],e.Args[1],user.Pos.X,user.Pos.Y);
            return;
        }
        if(e.Name=="door956_point")
        {
            user.SetOrigin((e.Args[0],e.Args[1],0),false);user.Angle=e.Args[2];
        }
        else
        {
            bool testing=e.Name=="door956_aim", inside=testing && e.Args[1]!=0;
            bool atlas=testing ? e.Args[2]!=0 : level.MapName!="MAP03";
            let it=ThinkerIterator.Create("CaelumHousePortal");
            CaelumHousePortal door;bool found=false;
            while((door=CaelumHousePortal(it.Next()))!=null)
            {
                if(door.args[0]!=e.Args[0] || (door.args[1]!=0)!=inside)continue;
                if(atlas!=(door is 'CaelumUrbanHousePortal'))continue;
                found=true;break;
            }
            if(!found){Console.Printf("CA956 FAIL missing portal %d",e.Args[0]);return;}
            double angle=door.Angle+(testing ? 0 : e.Args[2]);
            vector2 dir=(Cos(angle),Sin(angle));
            int distance=testing ? 34 : e.Args[1];
            user.SetOrigin(door.Pos+(dir.X*distance,dir.Y*distance,0),false);
            user.Angle=angle+180;
            if(testing)
            {
                user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
                user.Pitch=0;user.FindFloorCeiling();
                if(!user.TestMobjLocation() || !CaelumUseGeometry.AimedAt(user,door))
                {Console.Printf("CA956 FAIL invalid Use position %d on %s",e.Args[0],level.MapName);return;}
            }
            Console.Printf("CA956 DOOR id=%d pos=(%.1f,%.1f,%.1f) angle=%.1f invisible=%d alpha=%.2f",door.args[0],door.Pos.X,door.Pos.Y,door.Pos.Z,door.Angle,door.bInvisible,door.Alpha);
        }
        user.FindFloorCeiling();user.Pitch=0;user.Vel=(0,0,0);user.ClearInterpolation();
        Console.Printf("CA956 CAMERA map=%s pos=(%.1f,%.1f,%.1f) angle=%.1f fit=%d",level.MapName,user.Pos.X,user.Pos.Y,user.Pos.Z,user.Angle,user.TestMobjLocation());
    }
}

