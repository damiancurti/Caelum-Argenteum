// Generado por generate_transport_vehicles.py.
class CaelumTransportVehicleData : Object
{
    const TRAIN_HALF_LENGTH=352;
    const TRAIN_HALF_WIDTH=42;
    const TRAIN_HEIGHT=128;
    static clearscope vector3 TrainBoarding(){return (-96,-80,0);}
    static clearscope vector3 Position(String map,int mode)
    {
        if(map=="CABAIRES")
        {
            if(mode==3)return (1216,384,0);
            if(mode==5)return (1216,640,0);
            if(mode==6)return (640,1216,0);
            if(mode==4)return (5120,1232,-24);
        }
        if(map=="MAP03")
        {
            if(mode==5)return (-640,0,0);
            if(mode==6)return (-640,-256,0);
        }
        if(map=="TCOAST")
        {
            if(mode==5)return (-512,192,0);
            if(mode==6)return (-320,0,0);
        }
        return (0,0,0);
    }
}
