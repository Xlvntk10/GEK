import 'package:material_ui/material_ui.dart';

const academyGreen = Color(0xff456c43);
const academyBackground = Color(0xfff7f8fa);
const academyHero = Color(0xffeaf0e3);
const academyMuted = Color(0xff647069);
const academyWarning = Color(0xfffff5d8);

ThemeData buildAcademyTheme() => ThemeData(
  useMaterial3: true,
  scaffoldBackgroundColor: academyBackground,
  colorScheme: ColorScheme.fromSeed(seedColor: academyGreen, primary: academyGreen),
  appBarTheme: const AppBarTheme(
    backgroundColor: academyBackground,
    centerTitle: false,
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(48, 48),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    ),
  ),
  cardTheme: CardThemeData(
    color: Colors.white,
    elevation: 0,
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
  ),
);
