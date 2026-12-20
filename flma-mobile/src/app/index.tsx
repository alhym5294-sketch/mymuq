import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Link, router } from 'expo-router';
import { api, type HomeData } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors, HorizontalList, MediaCard, Section } from '@/components/MediaCard';

export default function HomeScreen() {
  const { user, logout } = useAuth();
  const [data, setData] = useState<HomeData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      setData(await api.home());
    } catch (e) {
      console.warn('home load failed', e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => { load(); }, []);

  if (loading) {
    return <ActivityIndicator color={colors.accent} style={{ flex: 1 }} />;
  }

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.bg }}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.accent} />}
    >
      <View style={styles.header}>
        <Text style={styles.logo}>فلا<Text style={{ color: colors.accent }}>ما</Text></Text>
        {user ? (
          <Pressable onPress={logout}>
            <Text style={styles.user}>{user.username} · خروج</Text>
          </Pressable>
        ) : (
          <Link href="/login" asChild>
            <Pressable><Text style={styles.user}>دخول</Text></Pressable>
          </Link>
        )}
      </View>

      <View style={styles.navRow}>
        <Pressable style={styles.navBtn} onPress={() => router.push('/movies')}>
          <Text style={styles.navText}>🎬 أفلام</Text>
        </Pressable>
        <Pressable style={styles.navBtn} onPress={() => router.push('/series')}>
          <Text style={styles.navText}>📺 مسلسلات</Text>
        </Pressable>
      </View>

      {data?.featured_movies?.length ? (
        <Section title="أفلام مميزة">
          <HorizontalList>{data.featured_movies.map(m => <MediaCard key={m.id} item={m} kind="movie" />)}</HorizontalList>
        </Section>
      ) : null}
      {data?.featured_series?.length ? (
        <Section title="مسلسلات مميزة">
          <HorizontalList>{data.featured_series.map(s => <MediaCard key={s.id} item={s} kind="series" />)}</HorizontalList>
        </Section>
      ) : null}
      {data?.latest_movies?.length ? (
        <Section title="أحدث الأفلام">
          <HorizontalList>{data.latest_movies.map(m => <MediaCard key={m.id} item={m} kind="movie" />)}</HorizontalList>
        </Section>
      ) : null}
      {data?.latest_series?.length ? (
        <Section title="أحدث المسلسلات">
          <HorizontalList>{data.latest_series.map(s => <MediaCard key={s.id} item={s} kind="series" />)}</HorizontalList>
        </Section>
      ) : null}
      {data?.top_movies?.length ? (
        <Section title="الأعلى تقييماً">
          <HorizontalList>{data.top_movies.map(m => <MediaCard key={m.id} item={m} kind="movie" />)}</HorizontalList>
        </Section>
      ) : null}

      {!data && <Text style={styles.empty}>تعذر تحميل المحتوى — تحقق من اتصالك بالخادم.</Text>}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 16 },
  logo: { fontSize: 26, fontWeight: '800', color: colors.text },
  user: { color: colors.muted, fontSize: 14 },
  navRow: { flexDirection: 'row', gap: 12, paddingHorizontal: 16, marginBottom: 8 },
  navBtn: { backgroundColor: colors.card, paddingVertical: 10, paddingHorizontal: 18, borderRadius: 20 },
  navText: { color: colors.text, fontSize: 14, fontWeight: '600' },
  empty: { color: colors.muted, textAlign: 'center', marginTop: 60, paddingHorizontal: 30 },
});
