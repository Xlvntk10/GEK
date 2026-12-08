import 'package:material_ui/material_ui.dart';
import '../providers/auth_controller.dart';
import '../theme/app_theme.dart';
import '../utils/validators.dart';
import 'register_screen.dart';

/// Экран 1. Вход по логину (или email) и паролю.
class LoginScreen extends StatefulWidget {
  final AuthController auth;
  const LoginScreen({super.key, required this.auth});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final form = GlobalKey<FormState>();
  final email = TextEditingController();
  final password = TextEditingController();
  bool hidden = true;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    await widget.auth.login(email.text, password.text);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: AnimatedBuilder(
              animation: widget.auth,
              builder: (context, _) => Form(
                key: form,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Icon(
                      Icons.auto_stories_rounded,
                      color: academyAccent,
                      size: 64,
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Academy AI',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 34, fontWeight: FontWeight.w900, letterSpacing: -1),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Английский, Python и IELTS — в твоём ритме.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 28),
                    TextFormField(
                      key: const Key('login-email'),
                      controller: email,
                      validator: Validation.login,
                      keyboardType: TextInputType.emailAddress,
                      autocorrect: false,
                      autofillHints: const [AutofillHints.username],
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                        labelText: 'Логин или email',
                        prefixIcon: Icon(Icons.person_outline),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const Key('login-password'),
                      controller: password,
                      validator: Validation.loginPassword,
                      obscureText: hidden,
                      autofillHints: const [AutofillHints.password],
                      onFieldSubmitted: (_) => submit(),
                      decoration: InputDecoration(
                        labelText: 'Пароль',
                        prefixIcon: const Icon(Icons.lock_outline),
                        suffixIcon: IconButton(
                          tooltip: hidden ? 'Показать пароль' : 'Скрыть пароль',
                          onPressed: () => setState(() => hidden = !hidden),
                          icon: Icon(
                            hidden ? Icons.visibility : Icons.visibility_off,
                          ),
                        ),
                      ),
                    ),
                    if (widget.auth.error case final String message) ...[
                      const SizedBox(height: 12),
                      Text(
                        message,
                        key: const Key('auth-error'),
                        style: TextStyle(
                          color: Theme.of(context).colorScheme.error,
                        ),
                      ),
                    ],
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      key: const Key('login-submit'),
                      onPressed: widget.auth.busy ? null : submit,
                      icon: widget.auth.busy
                          ? const SizedBox.square(
                              dimension: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.login),
                      label: const Text('Войти'),
                    ),
                    const SizedBox(height: 8),
                    TextButton(
                      key: const Key('open-register'),
                      onPressed: widget.auth.busy
                          ? null
                          : () {
                              widget.auth.clearError();
                              Navigator.of(context).push(
                                MaterialPageRoute(
                                  builder: (_) =>
                                      RegisterScreen(auth: widget.auth),
                                ),
                              );
                            },
                      child: const Text('Нет аккаунта? Зарегистрироваться'),
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      'Токен входа хранится в защищённом хранилище устройства (Android Keystore).',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 12, color: academyMuted),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    ),
  );
}
