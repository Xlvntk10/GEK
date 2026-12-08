import 'package:material_ui/material_ui.dart';

// Дизайн «Постер» (согласован 08.12.2026): чёрно-белая основа, фиолетовый акцент,
// лимонные плашки, плотная типографика, почти прямые углы. Без красного и зелёного.
const academyAccent = Color(0xff5b3fd6);
const academyBackground = Color(0xfff4f3ef);
const academyHero = Color(0xfff2e94e);
const academyMuted = Color(0xff5e5d58);
const academyWarning = Color(0xfffff7c2);
const academyInk = Color(0xff0b0b0c);
// Ошибки показываются тёмной охрой вместо красного (требование преподавателя).
const academyError = Color(0xff8a5a00);

final _corners = RoundedRectangleBorder(borderRadius: BorderRadius.circular(4));

ThemeData buildAcademyTheme() => ThemeData(
  useMaterial3: true,
  scaffoldBackgroundColor: academyBackground,
  colorScheme: ColorScheme.fromSeed(
    seedColor: academyAccent,
    primary: academyAccent,
    secondary: academyInk,
    tertiary: academyHero,
    error: academyError,
    surface: academyBackground,
  ),
  textTheme: const TextTheme(
    headlineLarge: TextStyle(fontWeight: FontWeight.w900, letterSpacing: -1),
    headlineMedium: TextStyle(fontWeight: FontWeight.w900, letterSpacing: -0.8),
    titleLarge: TextStyle(fontWeight: FontWeight.w800, letterSpacing: -0.4),
  ),
  appBarTheme: const AppBarTheme(
    backgroundColor: academyInk,
    foregroundColor: Colors.white,
    centerTitle: false,
  ),
  navigationBarTheme: NavigationBarThemeData(
    backgroundColor: academyInk,
    indicatorColor: academyHero,
    indicatorShape: _corners,
    iconTheme: WidgetStateProperty.resolveWith(
      (states) => IconThemeData(
        color: states.contains(WidgetState.selected) ? academyInk : Colors.white,
      ),
    ),
    labelTextStyle: const WidgetStatePropertyAll(
      TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600),
    ),
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(4)),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(48, 48),
      backgroundColor: academyInk,
      foregroundColor: Colors.white,
      textStyle: const TextStyle(fontWeight: FontWeight.w800, letterSpacing: 0.6),
      shape: _corners,
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size(48, 48),
      foregroundColor: academyInk,
      side: const BorderSide(color: academyInk, width: 2),
      shape: _corners,
    ),
  ),
  cardTheme: CardThemeData(
    color: Colors.white,
    elevation: 0,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(4),
      side: const BorderSide(color: Color(0xffe2e0d8)),
    ),
  ),
  chipTheme: ChipThemeData(shape: _corners),
);
