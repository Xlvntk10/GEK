import 'package:material_ui/material_ui.dart';
import '../theme/app_theme.dart';

/// Общие элементы интерфейса: страница-список, заголовок, карточка, уведомление.
Widget pageList(List<Widget> children) => Align(
  alignment: Alignment.topCenter,
  child: ConstrainedBox(
    constraints: const BoxConstraints(maxWidth: 760),
    child: ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
      children: children,
    ),
  ),
);

/// Страница формы: все поля строятся сразу, поэтому Form.validate() проверяет каждое,
/// даже прокрученное за пределы экрана (в ListView такие поля удаляются из дерева).
Widget formPage(List<Widget> children) => Align(
  alignment: Alignment.topCenter,
  child: SingleChildScrollView(
    padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 720),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: children,
      ),
    ),
  ),
);

Widget heading(String title, [String? subtitle]) => Padding(
  padding: const EdgeInsets.only(bottom: 20),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        style: const TextStyle(fontSize: 27, fontWeight: FontWeight.w700),
      ),
      if (subtitle != null) ...[
        const SizedBox(height: 8),
        Text(subtitle, style: const TextStyle(color: academyMuted)),
      ],
    ],
  ),
);

Widget panel(Widget child, {Color? color}) => Card(
  color: color,
  margin: const EdgeInsets.only(bottom: 14),
  child: Padding(padding: const EdgeInsets.all(20), child: child),
);

/// Уведомление (SnackBar) об успехе или ошибке операции.
void notice(BuildContext context, String message, {bool error = false}) {
  final messenger = ScaffoldMessenger.of(context);
  messenger.hideCurrentSnackBar();
  messenger.showSnackBar(
    SnackBar(
      content: Text(message),
      backgroundColor: error ? Theme.of(context).colorScheme.error : null,
      behavior: SnackBarBehavior.floating,
    ),
  );
}
