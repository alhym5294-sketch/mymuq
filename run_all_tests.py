"""
Unified Test Runner for Dalal Project
Runs both Django tests and custom AI integration tests
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


class TestRunner:
    """Unified test runner for Django and custom tests"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.results = {
            'django_tests': {'total': 0, 'passed': 0, 'failed': 0, 'errors': []},
            'custom_tests': {'total': 0, 'passed': 0, 'failed': 0, 'errors': []},
            'total_time': 0
        }
    
    def run_django_tests(self):
        """Run Django test suite"""
        print("=" * 60)
        print("🧪 Running Django Tests")
        print("=" * 60)
        
        start_time = time.time()
        
        try:
            # Run Django tests with keepdb for speed
            result = subprocess.run(
                [sys.executable, 'manage.py', 'test', 'properties', '--keepdb', '-v', '2'],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes timeout
            )
            
            elapsed = time.time() - start_time
            self.results['django_tests']['time'] = elapsed
            
            # Parse output
            output = result.stdout + result.stderr
            
            # Count tests from output
            if 'OK' in output:
                # Extract test count from "Ran X tests"
                for line in output.split('\n'):
                    if 'Ran' in line and 'test' in line:
                        try:
                            parts = line.split()
                            for i, part in enumerate(parts):
                                if part.isdigit():
                                    self.results['django_tests']['total'] = int(part)
                                    self.results['django_tests']['passed'] = int(part)
                                    break
                        except:
                            pass
            
            if result.returncode == 0:
                print(f"✅ Django Tests: PASSED")
                print(f"   Tests run: {self.results['django_tests']['total']}")
                print(f"   Time: {elapsed:.2f}s")
            else:
                print(f"❌ Django Tests: FAILED")
                print(f"   Return code: {result.returncode}")
                self.results['django_tests']['errors'].append(output)
                
        except subprocess.TimeoutExpired:
            print(f"❌ Django Tests: TIMEOUT")
            self.results['django_tests']['errors'].append("Test execution timed out")
        except Exception as e:
            print(f"❌ Django Tests: ERROR - {str(e)}")
            self.results['django_tests']['errors'].append(str(e))
        
        print()
    
    def run_custom_ai_tests(self):
        """Run custom AI integration tests"""
        print("=" * 60)
        print("🤖 Running Custom AI Integration Tests")
        print("=" * 60)
        
        start_time = time.time()
        
        # List of custom test files to run
        custom_test_files = [
            'properties/ai_simple_test.py',
            'properties/ai_autonomous_tests.py',
            'properties/ai_integration_tests.py',
            'properties/ai_market_tests.py',
            'properties/ai_proactive_tests.py',
            'properties/ai_production_tests.py'
        ]
        
        for test_file in custom_test_files:
            test_path = self.project_root / test_file
            if not test_path.exists():
                print(f"⚠️  Skipping {test_file} (not found)")
                continue
            
            print(f"\n📋 Running {test_file}...")
            
            try:
                result = subprocess.run(
                    [sys.executable, str(test_path)],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=60  # 1 minute per file
                )
                
                # Count as one test per file
                self.results['custom_tests']['total'] += 1
                
                if result.returncode == 0:
                    self.results['custom_tests']['passed'] += 1
                    print(f"   ✅ {test_file}: PASSED")
                else:
                    self.results['custom_tests']['failed'] += 1
                    print(f"   ❌ {test_file}: FAILED")
                    self.results['custom_tests']['errors'].append({
                        'file': test_file,
                        'error': result.stderr
                    })
                    
            except subprocess.TimeoutExpired:
                self.results['custom_tests']['failed'] += 1
                print(f"   ⏱️  {test_file}: TIMEOUT")
                self.results['custom_tests']['errors'].append({
                    'file': test_file,
                    'error': 'Test execution timed out'
                })
            except Exception as e:
                self.results['custom_tests']['failed'] += 1
                print(f"   ❌ {test_file}: ERROR - {str(e)}")
                self.results['custom_tests']['errors'].append({
                    'file': test_file,
                    'error': str(e)
                })
        
        elapsed = time.time() - start_time
        self.results['custom_tests']['time'] = elapsed
        print(f"\n⏱️  Custom AI Tests Time: {elapsed:.2f}s")
        print()
    
    def run_all_tests(self):
        """Run all tests (Django + Custom)"""
        print("🚀 Dalal Project - Unified Test Runner")
        print("=" * 60)
        print()
        
        total_start = time.time()
        
        # Run Django tests
        self.run_django_tests()
        
        # Run custom AI tests
        self.run_custom_ai_tests()
        
        total_elapsed = time.time() - total_start
        self.results['total_time'] = total_elapsed
        
        # Print summary
        self.print_summary()
        
        return self.results
    
    def print_summary(self):
        """Print test summary"""
        print("=" * 60)
        print("📊 Test Summary")
        print("=" * 60)
        
        # Django tests
        django = self.results['django_tests']
        print(f"\n🧪 Django Tests:")
        print(f"   Total: {django['total']}")
        print(f"   Passed: {django['passed']}")
        print(f"   Failed: {django['failed']}")
        if 'time' in django:
            print(f"   Time: {django['time']:.2f}s")
        
        # Custom tests
        custom = self.results['custom_tests']
        print(f"\n🤖 Custom AI Tests:")
        print(f"   Total: {custom['total']}")
        print(f"   Passed: {custom['passed']}")
        print(f"   Failed: {custom['failed']}")
        if 'time' in custom:
            print(f"   Time: {custom['time']:.2f}s")
        
        # Overall
        total = django['total'] + custom['total']
        passed = django['passed'] + custom['passed']
        failed = django['failed'] + custom['failed']
        
        print(f"\n📈 Overall:")
        print(f"   Total: {total}")
        print(f"   Passed: {passed}")
        print(f"   Failed: {failed}")
        print(f"   Success Rate: {(passed/total*100) if total > 0 else 0:.1f}%")
        print(f"   Total Time: {self.results['total_time']:.2f}s")
        
        # Errors
        if django['errors'] or custom['errors']:
            print(f"\n❌ Errors:")
            for error in django['errors']:
                print(f"   Django: {error}")
            for error in custom['errors']:
                print(f"   Custom: {error['file']}: {error['error']}")
        
        print("=" * 60)
        
        # Exit code
        if failed > 0:
            print(f"\n❌ Some tests failed")
            sys.exit(1)
        else:
            print(f"\n✅ All tests passed!")
            sys.exit(0)


def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        runner = TestRunner()
        
        if command == 'django':
            runner.run_django_tests()
        elif command == 'custom':
            runner.run_custom_ai_tests()
        elif command == 'all':
            runner.run_all_tests()
        else:
            print(f"Unknown command: {command}")
            print("Usage: python run_all_tests.py [django|custom|all]")
            sys.exit(1)
    else:
        # Default: run all tests
        runner = TestRunner()
        runner.run_all_tests()


if __name__ == '__main__':
    main()
