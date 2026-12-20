import React from 'react';
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Link } from 'expo-router';
import type { Movie, Series } from '@/lib/api';

export const colors = {
  bg: '#0f0f13',
  card: '#1a1a22',
  accent: '#e50914',
  text: '#f5f5f5',
  muted: '#9aa0a6',
};

export function MediaCard({ item, kind }: { item: Movie | Series; kind: 'movie' | 'series' }) {
  const href = kind === 'movie' ? `/movie/${item.id}` : `/serie/${item.id}`;
  const genres = (item.genres || []).map(g => g.name_ar || g.name).slice(0, 2).join('، ');
  return (
    <Link href={href as never} asChild>
      <Pressable style={styles.card}>
        {item.poster_url ? (
          <Image source={{ uri: item.poster_url }} style={styles.poster} resizeMode="cover" />
        ) : (
          <View style={[styles.poster, styles.posterEmpty]}>
            <Text style={{ fontSize: 32 }}>🎬</Text>
          </View>
        )}
        <View style={styles.info}>
          <Text style={styles.title} numberOfLines={1}>{item.title_ar || item.title}</Text>
          <Text style={styles.meta} numberOfLines={1}>
            {item.release_year ? `${item.release_year} · ` : ''}⭐ {item.rating || '—'}
            {genres ? ` · ${genres}` : ''}
          </Text>
        </View>
      </Pressable>
    </Link>
  );
}

export function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {children}
    </View>
  );
}

export function HorizontalList({ children }: { children: React.ReactNode }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12, paddingHorizontal: 16 }}>
      {children}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  card: { width: 140, backgroundColor: colors.card, borderRadius: 12, overflow: 'hidden' },
  poster: { width: '100%', aspectRatio: 2 / 3, backgroundColor: '#26262f' },
  posterEmpty: { alignItems: 'center', justifyContent: 'center' },
  info: { padding: 10 },
  title: { color: colors.text, fontSize: 13, fontWeight: '600' },
  meta: { color: colors.muted, fontSize: 11, marginTop: 4 },
  section: { marginTop: 20 },
  sectionTitle: { color: colors.text, fontSize: 17, fontWeight: '700', marginBottom: 10, paddingHorizontal: 16 },
});
