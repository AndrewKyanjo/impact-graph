# lineage-relate
In real ML projects, data flows through a chain: a raw database column feeds into a SQL or Python transform, which creates a feature, which trains an ML model, which powers a live API endpoint. If an engineer renames or drops one raw column, downstream models and APIs silently break.
