import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import { api, type Episode, type Season, type Series } from '@/lib/api';
import { colors } from '@/components/MediaCard';

export default function SerieDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [serie, setSerie] = useState<Series | null>(null);
  const [episodes, setEpisodes] = useState<Record<number, Episode[]>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const s = await api.serie(Number(id));
        setSerie(s);
        const map: Record<number, Episode[]> = {};
        for (const season of s.seasons || []) {
          const res = await api.episodes(season.id);
          map[season.id] = Array.isArray(res) ? res : res.results ?? [];
        }
        setEpisodes(map);
      } finally {
        setLoading(false);
      }
    })();
  }, [id]);

  if (loading) return <ActivityIndicator color={colors.accent} style={{ flex: 1 }} />;
  if (!serie) return <Text style={styles.empty}>المسلسل غير موجود</Text>;

  return (
    <ScrollView style={{ flex: 1, backgroundColor: colors.bg }} contentContainerStyle={{ padding: 16 }}>
      {serie.backdrop_url || serie.poster_url ? (
        <Image source={{ uri: serie.backdrop_url || serie.poster_url! }} style={styles.hero} resizeMode="cover" />
      ) : null}
      <Text style={styles.title}>{serie.title_ar || serie.title}</Text>
      <Text style={styles.sub}>{serie.title}</Text>
      <Text style={styles.meta}>
        📅 {serie.release_year || '—'} · ⭐ {serie.rating || '—'}
      </Text>
      <Text style={styles.meta}>🎬 {serie.director_ar || serie.director || '—'}</Text>
      <Text style={styles.genres}>
        {(serie.genres || []).map(g => g.name_ar || g.name).join(' · ')}
      </Text>
      <Text style={styles.desc}>{serie.description_ar || serie.description || ''}</Text>

      {(serie.seasons || []).map((season: Season) => (
        <View key={season.id} style={styles.season}>
          <Text style={styles.seasonTitle}>
            الموسم {season.season_number}{season.title_ar || season.title ? ` — ${season.title_ar || season.title}` : ''}
          </Text>
          {(episodes[season.id] || []).map((ep: Episode) => (
            <View key={ep.id} style={styles.ep}>
              <Text style={styles.epTitle}>الحلقة {ep.episode_number}: {ep.title_ar || ep.title}</Text>
              <Text style={styles.epMeta}>{ep.duration ? `${ep.duration} د` : ''}</Text>
            </View>
          ))}
          {(episodes[season.id] || []).length === 0 && (
            <Text style={styles.epEmpty}>لا حلقات بعد</Text>
          )}
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  hero: { width: '100%', aspectRatio: 16 / 9, borderRadius: 12, backgroundColor: '#26262f' },
  title: { color: colors.text, fontSize: 24, fontWeight: '800', marginTop: 14 },
  sub: { color: colors.muted, fontSize: 15, marginTop: 4 },
  meta: { color: colors.muted, fontSize: 14, marginTop: 8 },
  genres: { color: colors.accent, fontSize: 13, marginTop: 8 },
  desc: { color: '#ddd', fontSize: 15, lineHeight: 24, marginTop: 16 },
  season: { marginTop: 22 },
  seasonTitle: { color: colors.text, fontSize: 17, fontWeight: '700', marginBottom: 10 },
  ep: { flexDirection: 'row', justifyContent: 'space-between', backgroundColor: colors.card, borderRadius: 10, padding: 12, marginBottom: 8 },
  epTitle: { color: colors.text, fontSize: 14, flex: 1 },
  epMeta: { color: colors.muted, fontSize: 12 },
  epEmpty: { color: colors.muted, fontSize: 13 },
  empty: { color: colors.muted, textAlign: 'center', marginTop: 60 },
});
