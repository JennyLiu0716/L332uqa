import json
import re
import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import glob
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

class LatticeSurgeryDataOrganizer:
    def __init__(self, base_dir: str = "."):
        self.base_dir = Path(base_dir)
        self.data = []
        
    def load_port_results(self) -> pd.DataFrame:
        """Load and parse the main port_results.json file"""
        results_file = self.base_dir / "port_results.json"
        
        if not results_file.exists():
            raise FileNotFoundError(f"port_results.json not found in {self.base_dir}")
        
        with open(results_file, 'r') as f:
            results = json.load(f)
        
        df = pd.json_normalize(results)
        
        # Rename columns for consistency
        column_mapping = {
            'solve_success': 'status',
            'solve_time': 'solve_time_seconds'
        }
        df = df.rename(columns=column_mapping)
        
        # Convert status to string
        df['status'] = df['status'].apply(lambda x: 'SAT' if x else 'UNSAT')
        
        # Parse ports into more usable format
        df['ports_parsed'] = df['ports'].apply(self._parse_ports)
        
        return df
    
    def _parse_ports(self, ports_data: List[Dict]) -> List[Dict]:
        """Parse port data into standardized format"""
        parsed_ports = []
        for port in ports_data:
            parsed_port = {
                'i': port['location'][0],
                'j': port['location'][1],
                'k': port['location'][2],
                'd': port['direction'][1],  # K direction
                'e': port['direction'][0],  # + or -
                'z_basis': port['z_basis_direction']
            }
            parsed_ports.append(parsed_port)
        return parsed_ports
    
    def extract_dimacs_info(self, id_num: int) -> Dict:
        """Extract information from DIMACS file"""
        dimacs_file = self.base_dir / "dimacs" / f"{id_num}.dimacs"
        
        if not dimacs_file.exists():
            return {}
        
        try:
            with open(dimacs_file, 'r') as f:
                content = f.read()
            
            # Extract basic info from header
            info = {
                'dimacs_exists': True,
                'dimacs_size_bytes': os.path.getsize(dimacs_file)
            }
            
            # Find p cnf line
            p_cnf_match = re.search(r'p\s+cnf\s+(\d+)\s+(\d+)', content)
            if p_cnf_match:
                info['dimacs_vars'] = int(p_cnf_match.group(1))
                info['dimacs_clauses'] = int(p_cnf_match.group(2))
            
            return info
        except Exception as e:
            print(f"Error reading DIMACS for id {id_num}: {e}")
            return {}
    
    def parse_sat_log(self, id_num: int) -> Dict:
        """Parse Kissat SAT log file"""
        log_file = self.base_dir / "sat_log" / f"{id_num}.kissat"
        
        if not log_file.exists():
            return {}
        
        try:
            with open(log_file, 'r') as f:
                content = f.read()
            
            log_info = {}
            
            # Extract status
            if 's SATISFIABLE' in content:
                log_info['log_status'] = 'SAT'
            elif 's UNSATISFIABLE' in content:
                log_info['log_status'] = 'UNSAT'
            else:
                log_info['log_status'] = 'UNKNOWN'
            
            # Extract performance metrics
            patterns = {
                'conflicts': r'conflicts:\s+(\d+)',
                'decisions': r'decisions:\s+(\d+)',
                'propagations': r'propagations:\s+(\d+)',
                'process_time': r'process-time:\s+([\d.]+)\s+seconds',
                'memory_bytes': r'maximum-resident-set-size:\s+(\d+)\s+bytes'
            }
            
            for key, pattern in patterns.items():
                match = re.search(pattern, content)
                if match:
                    log_info[f'log_{key}'] = float(match.group(1)) if key == 'process_time' else int(match.group(1))
            
            # Extract percentage metrics
            percent_patterns = {
                'parse_percent': r'parse.*?([\d.]+)\s+%',
                'search_percent': r'search.*?([\d.]+)\s+%',
                'simplify_percent': r'simplify.*?([\d.]+)\s+%'
            }
            
            for key, pattern in percent_patterns.items():
                matches = re.findall(pattern, content)
                if matches:
                    log_info[f'log_{key}'] = float(matches[-1])
            
            return log_info
        except Exception as e:
            print(f"Error parsing SAT log for id {id_num}: {e}")
            return {}
    
    def load_solution_json(self, id_num: int) -> Dict:
        """Load solution JSON for SAT cases"""
        json_file = self.base_dir / "kis_lasre" / f"{id_num}.json"
        
        if not json_file.exists():
            return {}
        
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            # Extract relevant solution data
            solution_info = {
                'solution_exists': True,
                'n_i': data.get('n_i'),
                'n_j': data.get('n_j'),
                'n_k': data.get('n_k'),
                'n_p': data.get('n_p'),
                'n_s': data.get('n_s'),
                'port_cubes': data.get('port_cubes', []),
                'num_stabilizers': len(data.get('stabs', [])) if data.get('stabs') else 0
            }
            
            # Add stabilizer complexity if available
            if 'stabs' in data:
                stabs = data['stabs']
                # print(stabs)
                all_terms = [term for stab in stabs for term in stab]
                # print(all_terms)
                ki_count = sum(1 for term in all_terms if term.get('KI', 0) != 0)
                kj_count = sum(1 for term in all_terms if term.get('KJ', 0) != 0)
                
                solution_info.update({
                    'total_stab_terms': len(all_terms),
                    'ki_ratio': ki_count / max(1, len(all_terms)),
                    'kj_ratio': kj_count / max(1, len(all_terms))
                })
            
            return solution_info
        except Exception as e:
            print(f"Error loading solution JSON for id {id_num}: {e}")
            return {}
    
    def check_gltf_exists(self, id_num: int) -> Dict:
        """Check if GLTF file exists for SAT cases"""
        gltf_file = self.base_dir / "kis_gltf" / f"{id_num}.gltf"
        return {'gltf_exists': gltf_file.exists()}
    
    def extract_port_features(self, ports: List[Dict]) -> Dict:
        """Extract features from port configuration"""
        if not ports:
            return {}
        
        i_vals = [p['i'] for p in ports]
        j_vals = [p['j'] for p in ports]
        k_vals = [p['k'] for p in ports]
        directions = [p['d'] for p in ports]
        signs = [p['e'] for p in ports]
        z_bases = [p['z_basis'] for p in ports]
        
        # print(i_vals)
        features = {
            # Spatial features
            'num_ports': len(ports),
            'i_min': min(i_vals),
            'i_max': max(i_vals),
            'i_range': max(i_vals) - min(i_vals),
            'i_mean': np.mean(i_vals),
            'j_min': min(j_vals),
            'j_max': max(j_vals),
            'j_range': max(j_vals) - min(j_vals),
            'j_mean': np.mean(j_vals),
            'k_min': min(k_vals),
            'k_max': max(k_vals),
            'k_range': max(k_vals) - min(k_vals),
            'k_mean': np.mean(k_vals),
            
            # Direction features
            'all_k_direction': all(d == 'K' for d in directions),
            'num_k_direction': sum(1 for d in directions if d == 'K'),
            
            # Sign features
            'num_plus': sum(1 for s in signs if s == '+'),
            'num_minus': sum(1 for s in signs if s == '-'),
            'sign_balance': sum(1 if s == '+' else -1 for s in signs),
            'all_same_sign': len(set(signs)) == 1,
            'has_both_signs': '+' in signs and '-' in signs,
            
            # Z-basis features
            'num_i_basis': sum(1 for z in z_bases if z == 'I'),
            'num_j_basis': sum(1 for z in z_bases if z == 'J'),
            'all_same_basis': len(set(z_bases)) == 1,
            'mixed_basis': len(set(z_bases)) > 1,
            
            # Pattern features
            'is_planar': len(set(i_vals)) == 1 or len(set(j_vals)) == 1 or len(set(k_vals)) == 1,
            'is_2d_grid': (len(set(i_vals)) <= 2 and len(set(j_vals)) <= 2 and len(set(k_vals)) <= 2),
            'has_diagonal': (max(i_vals) - min(i_vals) > 0 and 
                           max(j_vals) - min(j_vals) > 0 and 
                           max(k_vals) - min(k_vals) > 0),
            
            # Compactness
            'volume': (max(i_vals) - min(i_vals) + 1) * 
                     (max(j_vals) - min(j_vals) + 1) * 
                     (max(k_vals) - min(k_vals) + 1),
            'port_density': len(ports) / max(1, (max(i_vals) - min(i_vals) + 1) * 
                                            (max(j_vals) - min(j_vals) + 1) * 
                                            (max(k_vals) - min(k_vals) + 1)),
            
            # Specific patterns
            'top_bottom_pairs': (k_vals.count(0) == 2 and k_vals.count(max(k_vals)) == 2),
            'all_same_k': len(set(k_vals)) == 1,
            'corners': all(i in [0, max(i_vals)] and j in [0, max(j_vals)] 
                          for i, j in zip(i_vals, j_vals)),
        }
        
        return features
    
    def organize_all_data(self) -> pd.DataFrame:
        """Organize all data from different sources into a single DataFrame"""
        print("Loading port_results.json...")
        df_main = self.load_port_results()
        
        all_data = []
        
        print(f"Processing {len(df_main)} experiments...")
        for idx, row in df_main.iterrows():
            id_num = row['id']
            print(f"  Processing ID {id_num}...")
            
            # Start with basic data
            experiment_data = {
                'id': id_num,
                'status': row['status'],
                'solve_time_seconds': row['solve_time_seconds'],
                'vars': row.get('vars'),
                'clauses': row.get('clauses'),
                'ports': row['ports_parsed']
            }
            
            # Add port features
            port_features = self.extract_port_features(row['ports_parsed'])
            experiment_data.update(port_features)
            
            # Add DIMACS info
            dimacs_info = self.extract_dimacs_info(id_num)
            experiment_data.update(dimacs_info)
            
            # Add SAT log info
            log_info = self.parse_sat_log(id_num)
            experiment_data.update(log_info)
            
            # Add solution info for SAT cases
            if row['status'] == 'SAT':
                solution_info = self.load_solution_json(id_num)
                experiment_data.update(solution_info)
                
                # Check GLTF
                gltf_info = self.check_gltf_exists(id_num)
                experiment_data.update(gltf_info)
            
            all_data.append(experiment_data)
        
        # Create DataFrame
        df = pd.DataFrame(all_data)
        
        # Add derived columns
        df['clauses_per_var'] = df['clauses'] / df['vars']
        df['time_per_var'] = df['solve_time_seconds'] / df['vars']
        df['time_per_clause'] = df['solve_time_seconds'] / df['clauses']
        
        # Sort by ID
        df = df.sort_values('id').reset_index(drop=True)
        
        print(f"\nData organization complete!")
        print(f"Total experiments: {len(df)}")
        print(f"SAT: {len(df[df['status'] == 'SAT'])}")
        print(f"UNSAT: {len(df[df['status'] == 'UNSAT'])}")
        
        return df
    
    def save_organized_data(self, df: pd.DataFrame, output_file: str = "organized_data.csv"):
        """Save organized data to CSV"""
        df.to_csv(output_file, index=False)
        print(f"\nOrganized data saved to: {output_file}")
        
        # Also save a summary
        summary_file = "data_summary.txt"
        with open(summary_file, 'w') as f:
            f.write("LATTICE SURGERY DATA SUMMARY\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Total experiments: {len(df)}\n")
            f.write(f"SAT cases: {len(df[df['status'] == 'SAT'])}\n")
            f.write(f"UNSAT cases: {len(df[df['status'] == 'UNSAT'])}\n\n")
            
            f.write("Columns available:\n")
            for col in df.columns:
                non_null = df[col].notna().sum()
                f.write(f"  - {col}: {non_null} non-null values\n")
        
        print(f"Summary saved to: {summary_file}")
        
        return output_file

# Analysis 1: Success Rate Analysis
class SuccessRateAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.sat_df = df[df['status'] == 'SAT'].copy()
        self.unsat_df = df[df['status'] == 'UNSAT'].copy()
    
    def analyze_success_rate(self):
        """Analyze what makes configurations SAT vs UNSAT"""
        print("\n" + "="*60)
        print("ANALYSIS 1: SUCCESS RATE ANALYSIS")
        print("="*60)
        
        # Basic statistics
        total = len(self.df)
        sat_count = len(self.sat_df)
        unsat_count = len(self.unsat_df)
        
        print(f"\nOverall Success Rate: {sat_count}/{total} = {sat_count/total:.2%}")
        
        # Analyze port features for SAT vs UNSAT
        feature_columns = [
            'num_i_basis', 'num_j_basis', 'all_same_basis', 'mixed_basis',
            'num_plus', 'num_minus', 'all_same_sign', 'has_both_signs',
            'i_range', 'j_range', 'k_range', 'volume', 'port_density',
            'is_planar', 'is_2d_grid', 'top_bottom_pairs', 'all_same_k'
        ]
        
        # Filter to columns that exist
        feature_columns = [f for f in feature_columns if f in self.df.columns]
        
        print("\nFeature Comparison (SAT vs UNSAT):")
        print("-" * 80)
        
        results = []
        for feature in feature_columns:
            if feature in self.df.columns:
                sat_mean = self.sat_df[feature].mean()
                unsat_mean = self.unsat_df[feature].mean()
                sat_std = self.sat_df[feature].std()
                unsat_std = self.unsat_df[feature].std()
                
                # Perform t-test if we have enough data
                if len(self.sat_df) > 1 and len(self.unsat_df) > 1:
                    t_stat, p_value = stats.ttest_ind(
                        self.sat_df[feature].dropna(),
                        self.unsat_df[feature].dropna(),
                        equal_var=False
                    )
                    significant = p_value < 0.05
                else:
                    t_stat, p_value, significant = np.nan, np.nan, False
                
                results.append({
                    'feature': feature,
                    'sat_mean': sat_mean,
                    'unsat_mean': unsat_mean,
                    'difference': sat_mean - unsat_mean,
                    'p_value': p_value,
                    'significant': significant
                })
                
                print(f"{feature:20s} SAT: {sat_mean:6.3f} ± {sat_std:5.3f} | "
                      f"UNSAT: {unsat_mean:6.3f} ± {unsat_std:5.3f} | "
                      f"Diff: {sat_mean-unsat_mean:6.3f} | "
                      f"{'SIG' if significant else '   '}")
        
        # Identify critical patterns for SAT
        print("\n\nCritical Patterns for SAT Success:")
        print("-" * 40)
        
        sat_patterns = {}
        for feature in ['all_same_basis', 'mixed_basis', 'all_same_sign', 
                       'has_both_signs', 'is_planar', 'top_bottom_pairs']:
            if feature in self.df.columns:
                sat_rate = self.df[self.df[feature] == True]['status'].apply(
                    lambda x: 1 if x == 'SAT' else 0).mean()
                unsat_rate = self.df[self.df[feature] == False]['status'].apply(
                    lambda x: 1 if x == 'SAT' else 0).mean()
                sat_patterns[feature] = (sat_rate, unsat_rate)
                
                print(f"{feature:20s} When True: {sat_rate:.2%} | When False: {unsat_rate:.2%}")
        
        # Create visualization
        self._plot_success_analysis(results, sat_patterns)
        
        return pd.DataFrame(results)
    
    def _plot_success_analysis(self, results, sat_patterns):
        """Create visualization for success analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Feature importance for SAT
        ax1 = axes[0, 0]
        sig_results = [r for r in results if r.get('significant', False)]
        if sig_results:
            sig_df = pd.DataFrame(sig_results)
            sig_df = sig_df.sort_values('difference', key=abs, ascending=False)
            ax1.barh(sig_df['feature'], sig_df['difference'])
            ax1.set_xlabel('Difference (SAT - UNSAT)')
            ax1.set_title('Significant Features for SAT Success')
            ax1.axvline(x=0, color='r', linestyle='--', alpha=0.3)
        
        # 2. SAT rate by pattern
        ax2 = axes[0, 1]
        if sat_patterns:
            patterns = list(sat_patterns.keys())
            sat_rates = [sat_patterns[p][0] for p in patterns]
            unsat_rates = [sat_patterns[p][1] for p in patterns]
            
            x = np.arange(len(patterns))
            width = 0.35
            ax2.bar(x - width/2, sat_rates, width, label='Pattern True', alpha=0.8)
            ax2.bar(x + width/2, unsat_rates, width, label='Pattern False', alpha=0.8)
            ax2.set_xticks(x)
            ax2.set_xticklabels(patterns, rotation=45, ha='right')
            ax2.set_ylabel('SAT Rate')
            ax2.set_title('SAT Rate by Pattern')
            ax2.legend()
            ax2.set_ylim(0, 1)
        
        # 3. Distribution comparison for key features
        ax3 = axes[1, 0]
        key_features = ['num_i_basis', 'i_range', 'port_density']
        key_features = [f for f in key_features if f in self.df.columns]
        
        if key_features and len(self.sat_df) > 0 and len(self.unsat_df) > 0:
            data_to_plot = []
            labels = []
            for feature in key_features[:3]:  # Plot up to 3 features
                data_to_plot.append(self.sat_df[feature].dropna().values)
                data_to_plot.append(self.unsat_df[feature].dropna().values)
                labels.append(f'SAT {feature}')
                labels.append(f'UNSAT {feature}')
            
            ax3.boxplot(data_to_plot, labels=labels)
            ax3.set_xticklabels(labels, rotation=45, ha='right')
            ax3.set_title('Feature Distribution Comparison')
            ax3.set_ylabel('Value')
        
        # 4. Success rate by configuration type
        ax4 = axes[1, 1]
        if 'all_same_basis' in self.df.columns and 'all_same_sign' in self.df.columns:
            config_groups = []
            sat_rates = []
            
            for same_basis in [True, False]:
                for same_sign in [True, False]:
                    mask = (self.df['all_same_basis'] == same_basis) & \
                           (self.df['all_same_sign'] == same_sign)
                    if mask.sum() > 0:
                        group_name = f"Basis:{'Same' if same_basis else 'Mixed'}, " \
                                   f"Sign:{'Same' if same_sign else 'Mixed'}"
                        config_groups.append(group_name)
                        sat_rate = self.df[mask]['status'].apply(
                            lambda x: 1 if x == 'SAT' else 0).mean()
                        sat_rates.append(sat_rate)
            
            if config_groups:
                ax4.barh(config_groups, sat_rates)
                ax4.set_xlabel('SAT Rate')
                ax4.set_title('SAT Rate by Configuration Type')
                ax4.set_xlim(0, 1)
                for i, v in enumerate(sat_rates):
                    ax4.text(v + 0.01, i, f'{v:.2%}', va='center')
        
        plt.tight_layout()
        plt.savefig('analysis1_success_rate.png', dpi=150, bbox_inches='tight')
        plt.show()

# Analysis 2: Performance Analysis
class PerformanceAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.sat_df = df[df['status'] == 'SAT'].copy()
    
    def analyze_performance(self):
        """Analyze performance metrics for SAT cases"""
        print("\n" + "="*60)
        print("ANALYSIS 2: PERFORMANCE ANALYSIS (SAT Cases Only)")
        print("="*60)
        
        if len(self.sat_df) == 0:
            print("No SAT cases to analyze!")
            return None
        
        print(f"\nAnalyzing {len(self.sat_df)} SAT cases...")
        
        # Basic performance statistics
        print("\nPerformance Statistics:")
        print("-" * 40)
        print(f"Average solve time: {self.sat_df['solve_time_seconds'].mean():.4f}s")
        print(f"Min solve time: {self.sat_df['solve_time_seconds'].min():.4f}s")
        print(f"Max solve time: {self.sat_df['solve_time_seconds'].max():.4f}s")
        print(f"Std solve time: {self.sat_df['solve_time_seconds'].std():.4f}s")
        
        if 'log_propagations' in self.sat_df.columns:
            print(f"\nAverage propagations: {self.sat_df['log_propagations'].mean():,.0f}")
            print(f"Average conflicts: {self.sat_df['log_conflicts'].mean():,.0f}")
            print(f"Average decisions: {self.sat_df['log_decisions'].mean():,.0f}")
        
        # Correlate port features with performance
        print("\n\nCorrelation with Solve Time:")
        print("-" * 60)
        
        # Features to correlate
        feature_columns = [
            'num_i_basis', 'num_j_basis', 'all_same_basis', 'mixed_basis',
            'num_plus', 'num_minus', 'sign_balance', 'all_same_sign', 'has_both_signs',
            'i_range', 'j_range', 'k_range', 'volume', 'port_density',
            'is_planar', 'is_2d_grid', 'top_bottom_pairs', 'all_same_k'
        ]
        
        feature_columns = [f for f in feature_columns if f in self.sat_df.columns]
        
        correlations = []
        for feature in feature_columns:
            if feature in self.sat_df.columns:
                # print(feature)
                # print(self.sat_df.columns)
                corr = self.sat_df[feature].corr(self.sat_df['solve_time_seconds'])
                p_value = self._calculate_p_value(
                    self.sat_df[feature].dropna(),
                    self.sat_df['solve_time_seconds'].dropna()
                )
                
                correlations.append({
                    'feature': feature,
                    'correlation': corr,
                    'abs_correlation': abs(corr),
                    'p_value': p_value,
                    'significant': p_value < 0.05 if not pd.isna(p_value) else False
                })
                
                sig_mark = "***" if p_value < 0.001 else "**" if p_value < 0.01 else "*" if p_value < 0.05 else ""
                print(f"{feature:20s} Corr: {corr:7.3f} {sig_mark}")
                print(feature, corr, abs(corr), p_value, sig_mark)
        
        # Sort by absolute correlation
        corr_df = pd.DataFrame(correlations)
        if not corr_df.empty:
            corr_df = corr_df.sort_values('abs_correlation', ascending=False)
            
            print("\n\nTop Features Affecting Solve Time:")
            print("-" * 40)
            for _, row in corr_df.head(10).iterrows():
                print(f"{row['feature']:20s} | Corr: {row['correlation']:6.3f} | "
                      f"p-value: {row['p_value']:6.4f}")
        
        # Analyze by configuration groups
        print("\n\nPerformance by Configuration Groups:")
        print("-" * 60)
        
        self._analyze_configuration_groups(corr_df)
        
        # Create visualizations
        self._plot_performance_analysis(corr_df)
        
        return corr_df
    
    def _calculate_p_value(self, x, y):
        """Calculate p-value for correlation"""
        if len(x) > 2 and len(y) > 2:
            try:
                return stats.pearsonr(x, y)[1]
            except:
                return np.nan
        return np.nan
    
    def _analyze_configuration_groups(self, corr_df):
        """Analyze performance by configuration groups"""
        group_analyses = []
        
        # Group 1: Basis uniformity
        if 'all_same_basis' in self.sat_df.columns:
            same_basis = self.sat_df[self.sat_df['all_same_basis'] == True]
            mixed_basis = self.sat_df[self.sat_df['all_same_basis'] == False]
            
            if len(same_basis) > 0 and len(mixed_basis) > 0:
                t_stat, p_value = stats.ttest_ind(
                    same_basis['solve_time_seconds'],
                    mixed_basis['solve_time_seconds'],
                    equal_var=False
                )
                
                group_analyses.append({
                    'group': 'Basis Uniformity',
                    'same_mean': same_basis['solve_time_seconds'].mean(),
                    'mixed_mean': mixed_basis['solve_time_seconds'].mean(),
                    'difference': same_basis['solve_time_seconds'].mean() - mixed_basis['solve_time_seconds'].mean(),
                    'p_value': p_value
                })
        
        # Group 2: Sign uniformity
        if 'all_same_sign' in self.sat_df.columns:
            same_sign = self.sat_df[self.sat_df['all_same_sign'] == True]
            mixed_sign = self.sat_df[self.sat_df['all_same_sign'] == False]
            
            if len(same_sign) > 0 and len(mixed_sign) > 0:
                t_stat, p_value = stats.ttest_ind(
                    same_sign['solve_time_seconds'],
                    mixed_sign['solve_time_seconds'],
                    equal_var=False
                )
                
                group_analyses.append({
                    'group': 'Sign Uniformity',
                    'same_mean': same_sign['solve_time_seconds'].mean(),
                    'mixed_mean': mixed_sign['solve_time_seconds'].mean(),
                    'difference': same_sign['solve_time_seconds'].mean() - mixed_sign['solve_time_seconds'].mean(),
                    'p_value': p_value
                })
        
        # Print group analysis
        for analysis in group_analyses:
            print(f"\n{analysis['group']}:")
            print(f"  Same: {analysis['same_mean']:.4f}s")
            print(f"  Mixed: {analysis['mixed_mean']:.4f}s")
            print(f"  Difference: {analysis['difference']:.4f}s")
            print(f"  p-value: {analysis['p_value']:.4f}")
            sig = "SIGNIFICANT" if analysis['p_value'] < 0.05 else "not significant"
            print(f"  Result: {sig}")
    
    def _plot_performance_analysis(self, corr_df):
        """Create visualizations for performance analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Top correlations
        ax1 = axes[0, 0]
        if not corr_df.empty:
            top_corr = corr_df.head(10).copy()
            colors = ['red' if c < 0 else 'green' for c in top_corr['correlation']]
            bars = ax1.barh(top_corr['feature'], top_corr['correlation'], color=colors)
            ax1.set_xlabel('Correlation with Solve Time')
            ax1.set_title('Top Features Correlated with Solve Time')
            ax1.axvline(x=0, color='black', linestyle='-', alpha=0.3)
            
            # Add correlation values
            for i, (bar, corr) in enumerate(zip(bars, top_corr['correlation'])):
                ax1.text(corr + (0.01 if corr >= 0 else -0.05), 
                        i, f'{corr:.2f}', 
                        va='center', 
                        color='black',
                        fontweight='bold')
        
        # 2. Solve time distribution
        ax2 = axes[0, 1]
        ax2.hist(self.sat_df['solve_time_seconds'], bins=20, alpha=0.7, edgecolor='black')
        ax2.set_xlabel('Solve Time (seconds)')
        ax2.set_ylabel('Frequency')
        ax2.set_title('Distribution of Solve Times (SAT Cases)')
        ax2.axvline(self.sat_df['solve_time_seconds'].mean(), 
                   color='red', linestyle='--', label=f'Mean: {self.sat_df["solve_time_seconds"].mean():.3f}s')
        ax2.legend()
        
        # 3. Performance by key features
        ax3 = axes[1, 0]
        key_features = ['all_same_basis', 'all_same_sign', 'is_planar']
        key_features = [f for f in key_features if f in self.sat_df.columns]
        
        if key_features:
            data_to_plot = []
            group_labels = []
            
            for feature in key_features:
                true_times = self.sat_df[self.sat_df[feature] == True]['solve_time_seconds']
                false_times = self.sat_df[self.sat_df[feature] == False]['solve_time_seconds']
                
                if len(true_times) > 0 and len(false_times) > 0:
                    data_to_plot.append(true_times)
                    data_to_plot.append(false_times)
                    group_labels.append(f'{feature}\nTrue')
                    group_labels.append(f'{feature}\nFalse')
            
            if data_to_plot:
                bp = ax3.boxplot(data_to_plot, labels=group_labels)
                ax3.set_ylabel('Solve Time (seconds)')
                ax3.set_title('Solve Time by Feature Value')
                ax3.set_xticklabels(group_labels, rotation=45, ha='right')
        
        # 4. Scatter plot: Port density vs solve time
        ax4 = axes[1, 1]
        if 'port_density' in self.sat_df.columns:
            ax4.scatter(self.sat_df['port_density'], 
                       self.sat_df['solve_time_seconds'],
                       alpha=0.6, s=50)
            ax4.set_xlabel('Port Density')
            ax4.set_ylabel('Solve Time (seconds)')
            ax4.set_title('Port Density vs Solve Time')
            
            # Add trendline
            try:
                z = np.polyfit(self.sat_df['port_density'].dropna(), 
                              self.sat_df['solve_time_seconds'].dropna(), 1)
                p = np.poly1d(z)
                x_range = np.linspace(self.sat_df['port_density'].min(), 
                                     self.sat_df['port_density'].max(), 100)
                ax4.plot(x_range, p(x_range), "r--", alpha=0.8, 
                        label=f'Corr: {self.sat_df["port_density"].corr(self.sat_df["solve_time_seconds"]):.3f}')
                ax4.legend()
            except:
                pass
        
        plt.tight_layout()
        plt.savefig('analysis2_performance.png', dpi=150, bbox_inches='tight')
        plt.show()

# Analysis 3: Problem Complexity Analysis
class ComplexityAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.df = df
    
    def analyze_complexity(self):
        """Analyze problem complexity metrics"""
        print("\n" + "="*60)
        print("ANALYSIS 3: PROBLEM COMPLEXITY ANALYSIS")
        print("="*60)
        
        print(f"\nTotal experiments: {len(self.df)}")
        
        # Basic complexity statistics
        print("\nProblem Size Statistics:")
        print("-" * 40)
        print(f"Average variables: {self.df['vars'].mean():.1f}")
        print(f"Average clauses: {self.df['clauses'].mean():.1f}")
        print(f"Average clauses/variable: {self.df['clauses_per_var'].mean():.2f}")
        
        # Complexity by status
        print("\n\nComplexity by Status:")
        print("-" * 40)
        for status in ['SAT', 'UNSAT']:
            status_df = self.df[self.df['status'] == status]
            if len(status_df) > 0:
                print(f"\n{status}:")
                print(f"  Variables: {status_df['vars'].mean():.1f} ± {status_df['vars'].std():.1f}")
                print(f"  Clauses: {status_df['clauses'].mean():.1f} ± {status_df['clauses'].std():.1f}")
                print(f"  Clauses/Var: {status_df['clauses_per_var'].mean():.3f} ± {status_df['clauses_per_var'].std():.3f}")
        
        # Correlation between port features and problem size
        print("\n\nCorrelation between Port Features and Problem Size:")
        print("-" * 60)
        
        feature_columns = [
            'num_i_basis', 'num_j_basis', 'mixed_basis',
            'has_both_signs', 'i_range', 'j_range', 'k_range',
            'volume', 'port_density', 'is_planar'
        ]
        
        feature_columns = [f for f in feature_columns if f in self.df.columns]
        
        complexity_metrics = ['vars', 'clauses', 'clauses_per_var']
        
        results = []
        for feature in feature_columns:
            for metric in complexity_metrics:
                if feature in self.df.columns and metric in self.df.columns:
                    corr = self.df[feature].corr(self.df[metric])
                    if not pd.isna(corr):
                        results.append({
                            'feature': feature,
                            'metric': metric,
                            'correlation': corr,
                            'abs_correlation': abs(corr)
                        })
        
        # Sort and display
        if results:
            results_df = pd.DataFrame(results)
            results_df = results_df.sort_values('abs_correlation', ascending=False)
            
            print("\nTop Correlations:")
            for _, row in results_df.head(15).iterrows():
                print(f"{row['feature']:20s} with {row['metric']:15s}: {row['correlation']:7.3f}")
        
        # Complexity vs solve time (for SAT cases)
        sat_df = self.df[self.df['status'] == 'SAT']
        if len(sat_df) > 0:
            print("\n\nComplexity vs Solve Time (SAT cases):")
            print("-" * 40)
            
            for metric in ['vars', 'clauses', 'clauses_per_var']:
                if metric in sat_df.columns:
                    corr = sat_df[metric].corr(sat_df['solve_time_seconds'])
                    print(f"{metric:20s}: Corr = {corr:6.3f}")
        
        # Create visualizations
        self._plot_complexity_analysis(sat_df if len(sat_df) > 0 else self.df)
        
        return results_df if 'results_df' in locals() else None
    
    def _plot_complexity_analysis(self, df):
        """Create visualizations for complexity analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Problem size distribution
        ax1 = axes[0, 0]
        if 'vars' in df.columns and 'clauses' in df.columns:
            ax1.scatter(df['vars'], df['clauses'], alpha=0.6, s=50)
            ax1.set_xlabel('Number of Variables')
            ax1.set_ylabel('Number of Clauses')
            ax1.set_title('Problem Size Distribution')
            
            # Color by status if available
            if 'status' in df.columns:
                colors = {'SAT': 'green', 'UNSAT': 'red'}
                for status, color in colors.items():
                    status_df = df[df['status'] == status]
                    ax1.scatter(status_df['vars'], status_df['clauses'], 
                               alpha=0.6, s=50, color=color, label=status)
                ax1.legend()
        
        # 2. Clauses per variable
        ax2 = axes[0, 1]
        if 'clauses_per_var' in df.columns:
            ax2.hist(df['clauses_per_var'], bins=20, alpha=0.7, edgecolor='black')
            ax2.set_xlabel('Clauses per Variable')
            ax2.set_ylabel('Frequency')
            ax2.set_title('Distribution of Clauses per Variable')
            ax2.axvline(df['clauses_per_var'].mean(), 
                       color='red', linestyle='--', 
                       label=f'Mean: {df["clauses_per_var"].mean():.2f}')
            ax2.legend()
        
        # 3. Complexity by port configuration
        ax3 = axes[1, 0]
        if 'mixed_basis' in df.columns:
            groups = []
            group_data = []
            
            if 'mixed_basis' in df.columns:
                for mixed in [True, False]:
                    group_data.append(df[df['mixed_basis'] == mixed]['clauses_per_var'].dropna())
                    groups.append(f'Mixed Basis: {mixed}')
            
            if group_data:
                bp = ax3.boxplot(group_data, labels=groups)
                ax3.set_ylabel('Clauses per Variable')
                ax3.set_title('Complexity by Port Configuration')
                ax3.set_xticklabels(groups, rotation=45, ha='right')
        
        # 4. Solve time vs problem size
        ax4 = axes[1, 1]
        sat_df = df[df['status'] == 'SAT'] if 'status' in df.columns else df
        
        if len(sat_df) > 0 and 'vars' in sat_df.columns:
            ax4.scatter(sat_df['vars'], sat_df['solve_time_seconds'], alpha=0.6, s=50)
            ax4.set_xlabel('Number of Variables')
            ax4.set_ylabel('Solve Time (seconds)')
            ax4.set_title('Solve Time vs Problem Size (SAT cases)')
            
            # Add trendline
            try:
                z = np.polyfit(sat_df['vars'].dropna(), 
                              sat_df['solve_time_seconds'].dropna(), 1)
                p = np.poly1d(z)
                x_range = np.linspace(sat_df['vars'].min(), 
                                     sat_df['vars'].max(), 100)
                ax4.plot(x_range, p(x_range), "r--", alpha=0.8)
                
                # Calculate and display correlation
                corr = sat_df['vars'].corr(sat_df['solve_time_seconds'])
                ax4.text(0.05, 0.95, f'Correlation: {corr:.3f}', 
                        transform=ax4.transAxes, fontsize=10,
                        verticalalignment='top',
                        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
            except:
                pass
        
        plt.tight_layout()
        plt.savefig('analysis3_complexity.png', dpi=150, bbox_inches='tight')
        plt.show()

# Analysis 4: Spatial and Configuration Pattern Analysis
class PatternAnalyzer:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.sat_df = df[df['status'] == 'SAT'].copy()
    
    def analyze_patterns(self):
        """Analyze spatial and configuration patterns"""
        print("\n" + "="*60)
        print("ANALYSIS 4: SPATIAL AND CONFIGURATION PATTERN ANALYSIS")
        print("="*60)
        
        if len(self.sat_df) == 0:
            print("No SAT cases to analyze!")
            return None
        
        print(f"\nAnalyzing {len(self.sat_df)} SAT cases for patterns...")
        
        # Identify common patterns in successful configurations
        print("\nCommon Patterns in SAT Cases:")
        print("-" * 40)
        
        patterns = {
            'Uniform Basis': 'all_same_basis',
            'Uniform Sign': 'all_same_sign',
            'Planar Arrangement': 'is_planar',
            '2D Grid': 'is_2d_grid',
            'Top-Bottom Pairs': 'top_bottom_pairs',
            'Same K Level': 'all_same_k'
        }
        
        pattern_stats = []
        for pattern_name, pattern_col in patterns.items():
            if pattern_col in self.sat_df.columns:
                pattern_true = self.sat_df[self.sat_df[pattern_col] == True]
                pattern_false = self.sat_df[self.sat_df[pattern_col] == False]
                
                if len(pattern_true) > 0:
                    true_percent = len(pattern_true) / len(self.sat_df) * 100
                    true_avg_time = pattern_true['solve_time_seconds'].mean()
                    pattern_stats.append({
                        'pattern': pattern_name,
                        'frequency_percent': true_percent,
                        'avg_solve_time': true_avg_time,
                        'count': len(pattern_true)
                    })
                    
                    print(f"{pattern_name:25s}: {true_percent:6.1f}% of SAT cases "
                          f"(avg time: {true_avg_time:.4f}s, n={len(pattern_true)})")
        
        # Analyze spatial arrangement patterns
        print("\n\nSpatial Arrangement Analysis:")
        print("-" * 40)
        
        # Group by i_range, j_range, k_range
        spatial_groups = self.sat_df.groupby(['i_range', 'j_range', 'k_range']).agg({
            'solve_time_seconds': ['mean', 'std', 'count'],
            'id': 'first'
        }).round(4)
        
        print(f"\nFound {len(spatial_groups)} unique spatial arrangements")
        
        if not spatial_groups.empty:
            print("\nSpatial Arrangements with Multiple Occurrences:")
            for idx, row in spatial_groups.iterrows():
                if row[('solve_time_seconds', 'count')] > 1:
                    print(f"  Range (i={idx[0]}, j={idx[1]}, k={idx[2]}): "
                          f"n={int(row[('solve_time_seconds', 'count')])}, "
                          f"mean time={row[('solve_time_seconds', 'mean')]:.4f}s")
        
        # Analyze Z-basis patterns
        print("\n\nZ-Basis Pattern Analysis:")
        print("-" * 40)
        
        if 'num_i_basis' in self.sat_df.columns and 'num_j_basis' in self.sat_df.columns:
            basis_patterns = defaultdict(list)
            for idx, row in self.sat_df.iterrows():
                pattern = f"I={int(row['num_i_basis'])}, J={int(row['num_j_basis'])}"
                basis_patterns[pattern].append(row['solve_time_seconds'])
            
            print("\nZ-Basis Distribution Patterns:")
            for pattern, times in sorted(basis_patterns.items()):
                print(f"  {pattern:15s}: n={len(times):2d}, "
                      f"avg time={np.mean(times):.4f}s ± {np.std(times):.4f}s")
        
        # Sign pattern analysis
        print("\n\nSign Pattern Analysis:")
        print("-" * 40)
        
        if 'num_plus' in self.sat_df.columns and 'num_minus' in self.sat_df.columns:
            sign_patterns = defaultdict(list)
            for idx, row in self.sat_df.iterrows():
                pattern = f"+={int(row['num_plus'])}, -={int(row['num_minus'])}"
                sign_patterns[pattern].append(row['solve_time_seconds'])
            
            print("\nSign Distribution Patterns:")
            for pattern, times in sorted(sign_patterns.items()):
                print(f"  {pattern:15s}: n={len(times):2d}, "
                      f"avg time={np.mean(times):.4f}s ± {np.std(times):.4f}s")
        
        # Identify optimal patterns
        print("\n\nOptimal Pattern Identification:")
        print("-" * 40)
        
        optimal_patterns = self._identify_optimal_patterns(pattern_stats)
        
        # Create visualizations
        self._plot_pattern_analysis(pattern_stats, spatial_groups)
        
        return {
            'pattern_stats': pd.DataFrame(pattern_stats),
            'spatial_groups': spatial_groups,
            'optimal_patterns': optimal_patterns
        }
    
    def _identify_optimal_patterns(self, pattern_stats):
        """Identify patterns that lead to best performance"""
        if not pattern_stats:
            return {}
        
        stats_df = pd.DataFrame(pattern_stats)
        
        # Sort by solve time (ascending = faster)
        stats_df = stats_df.sort_values('avg_solve_time')
        
        print("\nPatterns sorted by average solve time (fastest first):")
        print("-" * 50)
        for idx, row in stats_df.iterrows():
            print(f"{row['pattern']:25s}: {row['avg_solve_time']:.4f}s "
                  f"(frequency: {row['frequency_percent']:.1f}%)")
        
        # Identify patterns that are both frequent and fast
        if len(stats_df) >= 2:
            avg_time = stats_df['avg_solve_time'].mean()
            avg_freq = stats_df['frequency_percent'].mean()
            
            optimal = stats_df[
                (stats_df['avg_solve_time'] < avg_time) & 
                (stats_df['frequency_percent'] > avg_freq)
            ]
            
            if not optimal.empty:
                print("\nOptimal Patterns (faster than average and more frequent):")
                for idx, row in optimal.iterrows():
                    print(f"  ✓ {row['pattern']}")
        
        return stats_df.to_dict('records')
    
    def _plot_pattern_analysis(self, pattern_stats, spatial_groups):
        """Create visualizations for pattern analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Pattern frequency vs solve time
        ax1 = axes[0, 0]
        if pattern_stats:
            stats_df = pd.DataFrame(pattern_stats)
            scatter = ax1.scatter(stats_df['frequency_percent'], 
                                 stats_df['avg_solve_time'],
                                 s=stats_df['count']*50, alpha=0.7)
            
            # Add labels
            for idx, row in stats_df.iterrows():
                ax1.annotate(row['pattern'], 
                            (row['frequency_percent'], row['avg_solve_time']),
                            fontsize=9, alpha=0.8)
            
            ax1.set_xlabel('Frequency (%)')
            ax1.set_ylabel('Average Solve Time (s)')
            ax1.set_title('Pattern Frequency vs Solve Time')
            ax1.grid(True, alpha=0.3)
            
            # Add average lines
            ax1.axhline(stats_df['avg_solve_time'].mean(), color='r', 
                       linestyle='--', alpha=0.5, label='Avg time')
            ax1.axvline(stats_df['frequency_percent'].mean(), color='b', 
                       linestyle='--', alpha=0.5, label='Avg frequency')
            ax1.legend()
        
        # 2. Spatial arrangement performance
        ax2 = axes[0, 1]
        if not spatial_groups.empty:
            # Get top spatial arrangements by count
            top_spatial = spatial_groups.nlargest(5, ('solve_time_seconds', 'count'))
            
            if not top_spatial.empty:
                labels = [f"({i},{j},{k})" for i, j, k in top_spatial.index]
                means = top_spatial[('solve_time_seconds', 'mean')].values
                counts = top_spatial[('solve_time_seconds', 'count')].values
                
                x = np.arange(len(labels))
                bars = ax2.bar(x, means, alpha=0.7)
                ax2.set_xticks(x)
                ax2.set_xticklabels(labels)
                ax2.set_xlabel('Spatial Range (i,j,k)')
                ax2.set_ylabel('Average Solve Time (s)')
                ax2.set_title('Performance by Spatial Arrangement')
                
                # Add count labels
                for i, (bar, count) in enumerate(zip(bars, counts)):
                    height = bar.get_height()
                    ax2.text(bar.get_x() + bar.get_width()/2., height + 0.001,
                            f'n={int(count)}', ha='center', va='bottom', fontsize=9)
        
        # 3. Z-basis pattern distribution
        ax3 = axes[1, 0]
        if 'num_i_basis' in self.sat_df.columns and 'num_j_basis' in self.sat_df.columns:
            basis_counts = self.sat_df.groupby(['num_i_basis', 'num_j_basis']).size()
            
            if not basis_counts.empty:
                basis_counts = basis_counts.reset_index()
                scatter = ax3.scatter(basis_counts['num_i_basis'], 
                                     basis_counts['num_j_basis'],
                                     s=basis_counts[0]*100, alpha=0.7)
                
                ax3.set_xlabel('Number of I Basis Ports')
                ax3.set_ylabel('Number of J Basis Ports')
                ax3.set_title('Z-Basis Pattern Distribution')
                ax3.grid(True, alpha=0.3)
                
                # Add labels for points with multiple occurrences
                for idx, row in basis_counts.iterrows():
                    if row[0] > 1:
                        ax3.annotate(f'n={int(row[0])}', 
                                    (row['num_i_basis'], row['num_j_basis']),
                                    fontsize=8, alpha=0.8)
        
        # 4. Sign pattern heatmap
        ax4 = axes[1, 1]
        if 'num_plus' in self.sat_df.columns and 'num_minus' in self.sat_df.columns:
            # Create pivot table for heatmap
            pivot_data = self.sat_df.pivot_table(
                values='solve_time_seconds',
                index='num_plus',
                columns='num_minus',
                aggfunc='mean'
            ).fillna(0)
            
            if not pivot_data.empty:
                sns.heatmap(pivot_data, annot=True, fmt='.3f', cmap='YlOrRd', 
                           ax=ax4, cbar_kws={'label': 'Solve Time (s)'})
                ax4.set_xlabel('Number of - Ports')
                ax4.set_ylabel('Number of + Ports')
                ax4.set_title('Average Solve Time by Sign Pattern')
        
        plt.tight_layout()
        plt.savefig('analysis4_patterns.png', dpi=150, bbox_inches='tight')
        plt.show()

# Main execution
def main():
    # Initialize data organizer
    print("="*70)
    print("LATTICE SURGERY DATA ORGANIZATION AND ANALYSIS")
    print("="*70)
    
    organizer = LatticeSurgeryDataOrganizer(base_dir=".")
    
    # Step 1: Organize all data
    print("\n[STEP 1] Organizing all data from different sources...")
    df = organizer.organize_all_data()
    
    # Save organized data
    csv_file = organizer.save_organized_data(df, "lattice_surgery_organized_data.csv")
    
    # Step 2: Perform the 4 analyses
    print("\n" + "="*70)
    print("[STEP 2] Performing the 4 analyses...")
    print("="*70)
    
    # Analysis 1: Success Rate Analysis
    print("\n>>> Starting Analysis 1: Success Rate Analysis")
    success_analyzer = SuccessRateAnalyzer(df)
    success_results = success_analyzer.analyze_success_rate()
    
    # Save analysis results
    if success_results is not None:
        success_results.to_csv("analysis1_success_results.csv", index=False)
    
    # Analysis 2: Performance Analysis
    print("\n>>> Starting Analysis 2: Performance Analysis")
    performance_analyzer = PerformanceAnalyzer(df)
    performance_results = performance_analyzer.analyze_performance()
    
    if performance_results is not None:
        performance_results.to_csv("analysis2_performance_results.csv", index=False)
    
    # Analysis 3: Complexity Analysis
    print("\n>>> Starting Analysis 3: Problem Complexity Analysis")
    complexity_analyzer = ComplexityAnalyzer(df)
    complexity_results = complexity_analyzer.analyze_complexity()
    
    if complexity_results is not None:
        complexity_results.to_csv("analysis3_complexity_results.csv", index=False)
    
    # Analysis 4: Pattern Analysis
    print("\n>>> Starting Analysis 4: Spatial and Configuration Pattern Analysis")
    pattern_analyzer = PatternAnalyzer(df)
    pattern_results = pattern_analyzer.analyze_patterns()
    
    # Save pattern analysis results
    if pattern_results is not None:
        pattern_results['pattern_stats'].to_csv("analysis4_pattern_stats.csv", index=False)
        pattern_results['spatial_groups'].to_csv("analysis4_spatial_groups.csv")
    
    # Generate final report
    print("\n" + "="*70)
    print("ANALYSIS COMPLETE!")
    print("="*70)
    
    print("\nGenerated Files:")
    print("-" * 40)
    print("1. lattice_surgery_organized_data.csv - Complete dataset")
    print("2. data_summary.txt - Dataset summary")
    print("3. analysis1_success_results.csv - Success rate analysis")
    print("4. analysis2_performance_results.csv - Performance analysis")
    print("5. analysis3_complexity_results.csv - Complexity analysis")
    print("6. analysis4_pattern_stats.csv - Pattern analysis")
    print("7. analysis4_spatial_groups.csv - Spatial group analysis")
    print("\nVisualizations:")
    print("-" * 40)
    print("1. analysis1_success_rate.png")
    print("2. analysis2_performance.png")
    print("3. analysis3_complexity.png")
    print("4. analysis4_patterns.png")
    
    print("\n" + "="*70)
    print("KEY FINDINGS SUMMARY")
    print("="*70)
    
    # Quick summary
    sat_count = len(df[df['status'] == 'SAT'])
    total_count = len(df)
    
    print(f"\n• Success Rate: {sat_count}/{total_count} = {sat_count/total_count:.1%}")
    print(f"• Average solve time (SAT): {df[df['status'] == 'SAT']['solve_time_seconds'].mean():.4f}s")
    print(f"• Average solve time (UNSAT): {df[df['status'] == 'UNSAT']['solve_time_seconds'].mean():.4f}s")
    
    if 'port_density' in df.columns:
        sat_density = df[df['status'] == 'SAT']['port_density'].mean()
        print(f"• Average port density (SAT): {sat_density:.3f}")
    
    if 'all_same_basis' in df.columns:
        same_basis_sat_rate = df[df['all_same_basis'] == True]['status'].apply(
            lambda x: 1 if x == 'SAT' else 0).mean()
        print(f"• SAT rate with uniform basis: {same_basis_sat_rate:.1%}")

if __name__ == "__main__":
    main()