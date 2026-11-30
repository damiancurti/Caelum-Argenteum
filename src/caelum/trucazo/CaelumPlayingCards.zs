// Las cartas de mesa conservan sus propios frentes y dorso.
class CaelumPlayingCards : Object
{
    const DIRECTORY = "graphics/caelum/naipes/";

    static String SuitName(int suit)
    {
        static const String names[] = {"swords", "cups", "clubs", "coins"};
        return names[suit];
    }

    static String Face(int suit, int rank)
    {
        return DIRECTORY .. String.Format("%s_%02d.png", SuitName(suit), rank);
    }

    static String BackPath() { return DIRECTORY .. "back.png"; }

    static String FrontPath(int card)
    {
        if (!CaelumTarotService.Minor(card)) return BackPath();
        int suit = CaelumTarotService.Suit(card);
        int rank = CaelumTarotService.Rank(card);
        if (rank == 9) return DIRECTORY .. SuitName(suit) .. "_pips10.png";
        if (rank == 12) return DIRECTORY .. SuitName(suit) .. "_queen.png";
        if (rank == 10) return Face(suit, 11);
        if (rank == 11) return Face(suit, 10);
        return Face(suit, rank == 13 ? 12 : rank + 1);
    }
}
