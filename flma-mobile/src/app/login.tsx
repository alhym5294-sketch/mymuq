import React, { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { router } from 'expo-router';
import { useAuth } from '@/lib/auth';
import { colors } from '@/components/MediaCard';

export default function LoginScreen() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') {
        await login(username.trim(), password);
      } else {
        await register({ username: username.trim(), email: email.trim(), password });
      }
      router.back();
    } catch (e: any) {
      setError(e?.message || 'حدث خطأ');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.logo}>فلا<Text style={{ color: colors.accent }}>ما</Text></Text>

      <TextInput
        style={styles.input}
        placeholder="اسم المستخدم"
        placeholderTextColor={colors.muted}
        value={username}
        onChangeText={setUsername}
        autoCapitalize="none"
      />
      {mode === 'register' && (
        <TextInput
          style={styles.input}
          placeholder="البريد الإلكتروني"
          placeholderTextColor={colors.muted}
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          keyboardType="email-address"
        />
      )}
      <TextInput
        style={styles.input}
        placeholder="كلمة المرور"
        placeholderTextColor={colors.muted}
        value={password}
        onChangeText={setPassword}
        secureTextEntry
      />

      {!!error && <Text style={styles.error}>{error}</Text>}

      <Pressable style={styles.btn} onPress={submit} disabled={busy}>
        {busy ? <ActivityIndicator color="#fff" /> : (
          <Text style={styles.btnText}>{mode === 'login' ? 'دخول' : 'إنشاء حساب'}</Text>
        )}
      </Pressable>

      <Pressable onPress={() => setMode(mode === 'login' ? 'register' : 'login')}>
        <Text style={styles.switch}>
          {mode === 'login' ? 'ليس لديك حساب؟ سجّل' : 'لديك حساب؟ ادخل'}
        </Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, justifyContent: 'center', padding: 24 },
  logo: { fontSize: 34, fontWeight: '800', color: colors.text, textAlign: 'center', marginBottom: 36 },
  input: {
    backgroundColor: colors.card, color: colors.text, borderRadius: 10,
    padding: 14, marginBottom: 14, fontSize: 15,
  },
  btn: { backgroundColor: colors.accent, borderRadius: 10, padding: 15, alignItems: 'center', marginTop: 8 },
  btnText: { color: '#fff', fontWeight: '700', fontSize: 16 },
  switch: { color: colors.muted, textAlign: 'center', marginTop: 20, fontSize: 14 },
  error: { color: colors.accent, textAlign: 'center', marginBottom: 10 },
});
