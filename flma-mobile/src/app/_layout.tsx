import React from 'react';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '@/lib/auth';

export default function RootLayout() {
  return (
    <AuthProvider>
      <StatusBar style="light" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: '#0f0f13' },
          headerTintColor: '#fff',
          headerTitleStyle: { fontWeight: '700' },
          contentStyle: { backgroundColor: '#0f0f13' },
        }}
      >
        <Stack.Screen name="index" options={{ title: 'فلاما' }} />
        <Stack.Screen name="movies" options={{ title: 'أفلام' }} />
        <Stack.Screen name="series" options={{ title: 'مسلسلات' }} />
        <Stack.Screen name="movie/[id]" options={{ title: 'فيلم' }} />
        <Stack.Screen name="serie/[id]" options={{ title: 'مسلسل' }} />
        <Stack.Screen name="login" options={{ title: 'تسجيل الدخول', presentation: 'modal' }} />
      </Stack>
    </AuthProvider>
  );
}
