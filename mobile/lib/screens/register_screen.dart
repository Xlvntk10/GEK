import 'package:material_ui/material_ui.dart';
import '../providers/auth_controller.dart';
import '../utils/validators.dart';

/// Экран 2. Регистрация: имя, логин, email, пароль и его подтверждение.
class RegisterScreen extends StatefulWidget {
  final AuthController auth;
  const RegisterScreen({super.key, required this.auth});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final form = GlobalKey<FormState>();
  final name = TextEditingController();
  final username = TextEditingController();
  final email = TextEditingController();
  final password = TextEditingController();
  final confirm = TextEditingController();

  @override
  void dispose() {
    for (final c in [name, username, email, password, confirm]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    final ok = await widget.auth.register(
      name.text,
      email.text,
      password.text,
      username: username.text,
    );
    // После успешной регистрации корневой виджет сам покажет главный экран.
    if (ok && mounted) Navigator.of(context).popUntil((r) => r.isFirst);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Регистрация')),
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
                    TextFormField(
                      key: const Key('register-name'),
                      controller: name,
                      validator: Validation.name,
                      maxLength: 40,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                        labelText: 'Как к тебе обращаться?',
                        prefixIcon: Icon(Icons.person_outline),
                      ),
                    ),
                    const SizedBox(height: 4),
                    TextFormField(
                      key: const Key('register-username'),
                      controller: username,
                      validator: Validation.optionalUsername,
                      autocorrect: false,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                        labelText: 'Логин (необязательно)',
                        prefixIcon: Icon(Icons.alternate_email),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const Key('register-email'),
                      controller: email,
                      validator: Validation.email,
                      keyboardType: TextInputType.emailAddress,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                        labelText: 'Email',
                        prefixIcon: Icon(Icons.mail_outline),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const Key('register-password'),
                      controller: password,
                      validator: Validation.newPassword,
                      obscureText: true,
                      textInputAction: TextInputAction.next,
                      decoration: const InputDecoration(
                        labelText: 'Пароль',
                        helperText: 'Минимум 8 символов, буквы и цифры',
                        prefixIcon: Icon(Icons.lock_outline),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const Key('register-confirm'),
                      controller: confirm,
                      validator: Validation.confirmPassword(() => password.text),
                      obscureText: true,
                      onFieldSubmitted: (_) => submit(),
                      decoration: const InputDecoration(
                        labelText: 'Повторите пароль',
                        prefixIcon: Icon(Icons.lock_reset),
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
                      key: const Key('register-submit'),
                      onPressed: widget.auth.busy ? null : submit,
                      icon: const Icon(Icons.person_add_alt),
                      label: const Text('Создать аккаунт'),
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
